import ifcopenshell
import ifcopenshell.api
from pathlib import Path

def ifc_ekipman_export(dosya_yolu: str, mahal_adi: str = "Salon", ekipman_adi: str = "Radyatör-1"):
    """
    Hesaplanan bir ekipmani ve mahali 3D BIM (IFC) formatinda kaydeder.
    Revit, ArchiCAD veya Solibri gibi programlarda dogrudan acilabilir.
    """
    # 1. Yeni bir IFC projesi baslat
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="Harezmi Jarvis BIM Projesi")

    # 2. Birimleri ayarla (metre, kg, saniye)
    unit_assignment = ifcopenshell.api.run("unit.assign_unit", model)

    # 3. Hiyerarsi (Arazi -> Bina -> Kat)
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Arazi")
    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="Bina")
    storey = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Kat 1")
    
    ifcopenshell.api.run("aggregate.assign_object", model, products=[site], relating_object=project)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[building], relating_object=site)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[storey], relating_object=building)

    # 4. Mahal (Oda) Olustur
    space = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSpace", name=mahal_adi)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[space], relating_object=storey)

    # 5. Mekanik Ekipman (Ornegin Radyator) Olustur
    # IfcFlowTerminal, mekanik tesisatta radyator, menfez, VAV gibi son ekipmanlar icin kullanilir.
    ekipman = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcFlowTerminal", name=ekipman_adi)
    
    # Ekipmani kata ve mahale bagla
    ifcopenshell.api.run("spatial.assign_container", model, products=[ekipman], relating_structure=storey)
    ifcopenshell.api.run("spatial.assign_container", model, products=[ekipman], relating_structure=space)

    # 6. IFC dosyasini kaydet
    yol = Path(dosya_yolu)
    model.write(str(yol))
    print(f"BIM Modeli basariyla olusturuldu: {yol.absolute()}")
    print(f"Icindekiler: {mahal_adi} icine yerlestirilmis {ekipman_adi}")

if __name__ == "__main__":
    # Cikti dosyasini proje kokune kaydet
    ifc_ekipman_export("Harezmi_Jarvis_BIM_Model.ifc")
