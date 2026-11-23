from functools import cache
from typing import Annotated, Any, Optional, get_args, get_origin

from pydantic import BaseModel, TypeAdapter, ValidationError

from app.domain.form_models import unanswered


def _nested_model(annotation: Any) -> tuple[Optional[type[BaseModel]], bool]:
    """The model inside `annotation` (through Optional/Annotated) and whether it is a list of them."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation, False
    for arg in get_args(annotation):
        model, many = _nested_model(arg)
        if model:
            return model, many or get_origin(annotation) is list
    return None, False


@cache
def _adapter(model: type[BaseModel], name: str) -> TypeAdapter:
    field = model.model_fields[name]
    return TypeAdapter(Annotated[field.annotation, *field.metadata] if field.metadata else field.annotation)


def _walk(model: type[BaseModel], data: dict, loc: tuple) -> tuple[BaseModel, list[tuple]]:
    """Builds a lenient instance of `model` from a draft and collects the locs still to be answered.

    Invalid answers count as unanswered. A missing required section is walked as empty, so its
    required fields are listed individually; a missing optional section does not apply yet.
    """
    values: dict[str, Any] = {}
    missing: list[tuple] = []
    for name, field in model.model_fields.items():
        key = field.alias or name
        raw = data[key] if key in data else data.get(name)
        nested, many = _nested_model(field.annotation)
        if nested and many and isinstance(raw, list):
            values[name] = []
            for index, item in enumerate(raw):
                instance, item_missing = _walk(nested, item if isinstance(item, dict) else {}, loc + (key, index))
                values[name].append(instance)
                missing += item_missing
        elif nested and not many and (isinstance(raw, dict) or (raw is None and field.is_required())):
            values[name], section_missing = _walk(nested, raw or {}, loc + (key,))
            missing += section_missing
        else:
            try:
                values[name] = None if raw is None else _adapter(model, name).validate_python(raw)
            except ValidationError:
                values[name] = None
            if values[name] is None and field.is_required():
                missing.append(loc + (key,))

    instance = model.model_construct(**values)
    for rule in getattr(model, "rules", ()):
        if rule.when(instance):
            missing += [loc + path_loc for path in rule.requires if (path_loc := unanswered(instance, path))]
    return instance, missing


def find_missing_fields(model: type[BaseModel], form_content: dict) -> list[str]:
    """Every field the form still needs, given the answers so far, as /validate-form `field_path`s."""
    _, missing = _walk(model, form_content, ())
    return [" -> ".join(map(str, loc)) for loc in dict.fromkeys(missing)]
