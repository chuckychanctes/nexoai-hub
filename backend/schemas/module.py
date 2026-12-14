from typing import Literal

from pydantic import BaseModel


class ModuleSchema(BaseModel):
    id: str
    name: str
    description: str
    category: str
    status: Literal[
        "active",
        "pending",
        "disabled",
        "error",
    ] = "pending"
