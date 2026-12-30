import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import gitmk_sbom as s
from scripts import gitmk_sbom_lookup as l


class SBOMTests(unittest.TestCase):
    def fixture(self):
        rows=[s.component("npm","demo","1.0.0")]
        row=rows[0]
        return {"scope":"observed-lockfile-component-inventory-not-complete-closure","components":[
            {k:row[k] for k in ("purl","ecosystem","name","version")}|{
                "declared_licenses":[],"direct_name_match":True,"advisory_status":"not-checked"}]}

    def test_npm_lock_preserves_license_and_occurrence(self):
        text=json.dumps({"lockfileVersion":3,"packages":{"":{"dependencies":{"demo":"1.0.0"}},
                         "node_modules/demo":{"version":"1.0.0","license":"MIT","integrity":"sha512-example"},
                         "node_modules/demo/node_modules/other":{"version":"2.0.0"}}})
        rows,unknown=s.npm_lock(text)
        self.assertEqual(unknown,0)
        self.assertTrue(rows[0]["direct_name_match"])
        self.assertEqual(rows[0]["license_declared"],"MIT")
        self.assertFalse(rows[1]["direct_name_match"])

    def test_pnpm_reader_rejects_duplicate_or_unsupported_keys(self):
        text="lockfileVersion: '9.0'\npackages:\n  '@scope/demo@1.0.0':\n    resolution: {integrity: sha512-AAAA}\nsnapshots:\n"
        rows,_=s.pnpm_lock(text,{"@scope/demo"})
        self.assertEqual(rows[0]["purl"],"pkg:npm/%40scope/demo@1.0.0")
        self.assertTrue(rows[0]["integrity_declared"])
        with self.assertRaises(ValueError):
            s.pnpm_lock(text.replace("snapshots:", "  '@scope/demo@1.0.0':\nsnapshots:"),set())
        with self.assertRaises(ValueError):
            s.pnpm_lock(text.replace("'9.0'","'8.0'"),set())

    def test_uv_local_package_is_not_registry_component(self):
        text='version = 1\n[[package]]\nname = "LOCAL"\nversion = "1.0"\nsource = { editable = "." }\n[[package]]\nname = "Demo_Pkg"\nversion = "2.0"\nsource = { registry = "example" }\n'
        rows,unknown=s.uv_lock(text)
        self.assertEqual(unknown,1)
        self.assertEqual(rows[0]["name"],"demo-pkg")

    def test_uv_direct_matches_include_local_optional_and_dev_groups(self):
        text = '''version = 1
[[package]]
name = "local"
version = "1.0"
source = { editable = "." }
dependencies = [{name = "Base_Pkg"}]
[package.optional-dependencies]
reports = [{name = "Optional_Pkg"}]
[package.dev-dependencies]
dev = [{name = "Dev_Pkg"}]
[[package]]
name = "base-pkg"
version = "1.0"
source = { registry = "example" }
dependencies = [{name = "transitive"}]
[[package]]
name = "optional-pkg"
version = "1.0"
source = { registry = "example" }
[[package]]
name = "dev-pkg"
version = "1.0"
source = { registry = "example" }
[[package]]
name = "transitive"
version = "1.0"
source = { registry = "example" }
'''
        rows, unknown = s.uv_lock(text)
        self.assertEqual(unknown, 1)
        self.assertEqual({r["name"] for r in rows if r["direct_name_match"]},
                         {"base-pkg", "optional-pkg", "dev-pkg"})
        self.assertFalse(next(r for r in rows if r["name"] == "transitive")["direct_name_match"])

    def test_uv_invalid_group_fails_closed(self):
        text = 'version = 1\n[[package]]\nname = "local"\nversion = "1.0"\nsource = { editable = "." }\noptional-dependencies = ["invalid"]\n'
        with self.assertRaisesRegex(ValueError, "dependency group map"):
            s.uv_lock(text)

    def test_external_spec_is_not_published(self):
        row=s.direct("npm","demo","git+ssh://host/private","dependencies")
        self.assertIsNone(row["specifier"])
        self.assertEqual(row["specifier_kind"],"external-or-unparsed")

    def test_advisory_and_license_enrichment_never_authorizes(self):
        inv=self.fixture(); row=inv["components"][0]
        batches=[{"queries_sha256":hashlib.sha256(s.osv_query([row])).hexdigest(),
                  "response_sha256":"a"*64,"results":[{"purl":row["purl"],"ids":["GHSA-demo"]}]}]
        registry=[{"purl":row["purl"],"status":"metadata-observed","license":"SEE LICENSE IN LICENSE","sha256":"b"*64}]
        inv["activation"]=False
        result=s.enrich(inv,batches,registry)
        self.assertEqual(result["advisory_components_with_matches"],1)
        self.assertEqual(result["license_unknown_after_observations"],1)
        self.assertFalse(result["activation"])

    def test_wrong_advisory_identity_rejected(self):
        inv=self.fixture()
        with self.assertRaisesRegex(ValueError,"query digest"):
            s.enrich(inv,[{"queries_sha256":"a"*64,"results":[]}],[])

    def test_lookup_failure_not_no_match(self):
        row=self.fixture()["components"][0]
        with patch.object(l,"fetch",side_effect=OSError):
            self.assertIn("error",l.advisory_batch([row]))
            self.assertEqual(l.registry_observation(row)["status"],"unavailable")

    def test_cyclonedx_marks_scope_incomplete(self):
        output=s.cyclonedx(self.fixture())
        self.assertEqual(output["bomFormat"],"CycloneDX")
        self.assertEqual(output["compositions"],[{"aggregate":"incomplete"}])
        self.assertEqual(len(output["components"]),1)

    def test_public_json_preserves_address_shaped_version(self):
        row=s.component("pypi","demo",".".join(("1","2","3","4")))
        value={"components":[row],"locks":[{"components":[row["purl"]]}]}
        self.assertEqual(json.loads(s.public_json(value)),value)
        self.assertNotIn(row["version"],s.public_json(value))

    def test_public_evidence_counts_and_safety(self):
        root=Path(__file__).resolve().parents[1]/"references"
        j=json.loads((root/"gitmk-sbom-2026-12-28.json").read_text(encoding="utf-8"))
        prior=json.loads((root/"gitmk-companions-2026-12-27.json").read_text(encoding="utf-8"))
        self.assertEqual(j["controls_verified"],45)
        self.assertEqual(j["unique_components"],1406)
        self.assertEqual(j["package_occurrences"],1637)
        self.assertEqual(j["advisory_queries_observed"],1406)
        self.assertEqual(j["advisory_components_with_matches"],21)
        self.assertEqual(j["distinct_advisory_ids"],49)
        self.assertEqual(j["registry_targets"],104)
        self.assertEqual(j["registry_metadata_observed"],98)
        self.assertEqual(j["license_unknown_after_observations"],995)
        correction=j["uv_direct_match_correction"]
        self.assertEqual(correction["added_registry_targets"],16)
        self.assertEqual(correction["added_metadata_observed"],10)
        self.assertTrue(correction["prior_observations_retained"])
        uv=next(r for r in j["locks"] if r["path"]=="uv.lock")
        self.assertEqual(uv["direct_name_matches"],31)
        candidates=[r for r in j["components"] if r["ecosystem"]=="pypi" and
                    r["name"] in correction["new_target_names"]]
        self.assertEqual(len(candidates),16)
        self.assertTrue(all(r["direct_name_match"] and "registry_license_observation" in r
                            for r in candidates))
        self.assertEqual(sum(r["registry_license_observation"]["status"]=="unavailable"
                             for r in candidates),6)
        self.assertEqual({(r["repo"],r["path"],r["blob"]) for section in ("locks","manifests","legal_controls") for r in j[section]},
                         {(r["repo"],r["path"],r["blob"]) for r in prior["controls"]})
        for key in ("dependency_closure_verified","file_rights_verified","runtime_verified","activation"):
            self.assertFalse(j[key])
