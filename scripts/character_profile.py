"""Strict original avatar and shot contracts, independent of renderer runtime."""
import hashlib
import json
import re
from .design_to_motion import require

DEFAULT={"skin":"#C18C66","hair":"#342820","shirt":"#176F83","pants":"#25354E",
         "hair_style":"short","outfit":"jacket","accessory":"scarf","accent":"#D9A657",
         "fabric":"woven","build":"medium"}
OPTIONS={"hair_style":["short","curly","long"],"outfit":["jacket","casual","formal"],
         "accessory":["none","scarf","glasses"],"fabric":["plain","woven"],"build":["slim","medium","broad"]}
COLORS=("skin","hair","shirt","pants","accent")
SHOTS=("wide","medium","close","orbit")
ACTING=("calm","explain","curious","confident")

def normalize(profile):
    require(isinstance(profile,dict) and set(profile)==set(DEFAULT),"invalid character fields")
    result=dict(profile)
    for key in COLORS:
        require(isinstance(result[key],str) and re.fullmatch(r"#[0-9a-fA-F]{6}",result[key]),"invalid character color")
        result[key]=result[key].upper()
    for k,choices in OPTIONS.items():require(result[k] in choices,"unsupported character option")
    return result

def identity(profile):
    return hashlib.sha256(json.dumps(normalize(profile),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def direction(value):
    require(isinstance(value,dict) and set(value)=={"shot","acting"} and value["shot"] in SHOTS
            and value["acting"] in ACTING,"invalid direction")
    return dict(value)
