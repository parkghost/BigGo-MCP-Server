from pydantic import BaseModel

"""
Example:

{"result": true, "nindex": "tw_pec_momoshop", "region": "tw"}

Unknown store:

{"result": false}
"""


class NindexFromUrlAPIRet(BaseModel):
    result: bool
    nindex: str | None = None
    region: str | None = None
