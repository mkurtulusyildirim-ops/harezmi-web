import ifcopenshell

def mahalleri_oku(dosya_yolu: str) -> list:
    """IFC dosyasindan mahalleri (IfcSpace) okur."""
    model = ifcopenshell.open(dosya_yolu)
    mahaller = []
    for space in model.by_type("IfcSpace"):
        mahal = {
            "id": space.GlobalId,
            "ad": space.Name,
            "tip": "IfcSpace"
        }
        try:
            if hasattr(space, "IsDefinedBy"):
                for rel in space.IsDefinedBy:
                    if rel.is_a("IfcRelDefinesByProperties"):
                        prop_set = rel.RelatingPropertyDefinition
                        if prop_set.is_a("IfcPropertySet"):
                            for prop in prop_set.HasProperties:
                                if prop.Name in ["NetFloorArea", "GrossFloorArea", "Volume"]:
                                    mahal[prop.Name] = prop.NominalValue.wrappedValue
        except Exception:
            pass
        mahaller.append(mahal)
    return mahaller
