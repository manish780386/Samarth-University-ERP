from rest_framework import serializers


class BaseSerializer(serializers.ModelSerializer):
    """Adds `<fk>_label` for every foreign key and a `label` for the object itself."""

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for f in instance._meta.fields:
            if (f.many_to_one or f.one_to_one) and f.name in data:
                obj = getattr(instance, f.name, None)
                data[f"{f.name}_label"] = str(obj) if obj is not None else None
        data["label"] = str(instance)
        return data


_cache = {}


def make_serializer(model, exclude=(), readonly=(), optional=()):
    key = (model, tuple(exclude), tuple(readonly), tuple(optional))
    if key in _cache:
        return _cache[key]
    ex = list(exclude)
    for n in ("is_deleted", "deleted_at"):
        if any(f.name == n for f in model._meta.fields):
            ex.append(n)
    attrs = {"model": model, "exclude": tuple(ex)}
    if readonly:
        attrs["read_only_fields"] = tuple(readonly)
    if optional:
        attrs["extra_kwargs"] = {f: {"required": False} for f in optional}
    cls = type(f"{model.__name__}AutoSerializer", (BaseSerializer,), {"Meta": type("Meta", (), attrs)})
    _cache[key] = cls
    return cls
