from dataclasses import dataclass


@dataclass
class Tag:

    name: str
    category: str = ""
    description: str = ""
    active: bool = True

    def __str__(self):
        return self.name