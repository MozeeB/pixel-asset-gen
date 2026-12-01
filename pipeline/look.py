"""Choose which look steps apply to which asset. The steps themselves live in engine/look.py."""
from collections.abc import Callable

from PIL import Image

from engine import look
from sprites.registry import CATEGORIES

LOOKS = ("classic", "vivid")
COBBLED = {"stone", "dirt"}

ImageFn = Callable[[Image.Image], Image.Image]


def look_steps(name: str, category: str, sub_category: str = "") -> list[ImageFn]:
    """Steps for the vivid look, in the order they run. The grade always runs last."""
    traits = CATEGORIES[category]
    steps: list[ImageFn] = []
    if traits.vivid_rim:
        steps += [look.edge_shade, look.rim_light]
    if name == "lava":
        steps.append(look.lava_core)
    if category == "terrain" and name in COBBLED:
        steps.append(look.cobble)
    if "autotile" in sub_category:
        steps.append(look.darken_edges)
    if traits.vivid_shadow:
        steps.append(look.contact_shadow)
    if traits.vivid_glow:
        steps.append(look.glow)
    return [*steps, look.grade]


def look_fn(style: str, name: str, category: str, sub_category: str = "") -> ImageFn | None:
    """One function that applies the whole look to a frame, or None for the classic look."""
    if style == "classic":
        return None
    steps = look_steps(name, category, sub_category)

    def apply(img: Image.Image) -> Image.Image:
        for step in steps:
            img = step(img)
        return img
    return apply
