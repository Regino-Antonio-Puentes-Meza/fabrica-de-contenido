"""Lo que va después de la cara y también es del personaje: esqueleto, posturas y lo que necesita para coger cosas."""
import bpy
from mathutils import Matrix

import agarre as G
import estados
import esqueleto as S


def pelo_visible(si):
    """Los modificadores del pelo, encendidos o no: apagados, mover un hueso no obliga a peinar otra vez."""
    for o in bpy.data.objects:
        if o.type == "CURVES":
            for m in o.modifiers: m.show_viewport = si


def haz(rig0, piel, ancla, ctl, geo, cara, nombre):
    k, alto = cara.k, cara.tope; pelo_visible(False); piel.modifiers["Subdivisión"].show_viewport = False
    rig = S.genera(rig0, piel, ctl, nombre); rig["escala"], rig["alto"] = k, alto
    ancla.parent = rig; ancla.parent_type = "BONE"; ancla.parent_bone = "DEF-spine.006"; bpy.context.view_layer.update(); ancla.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
    S.mandos_de_dedos(rig); S.posturas(rig, alto / 1.7); G.prepara(rig, ctl, k, "R"); G.prepara(rig, ctl, k, "L"); estados.en_personaje(rig, list(geo.objects), alto, [tuple(rig.data.bones["ORG-hand." + l].tail_local) for l in "LR"]); pelo_visible(True); piel.modifiers["Subdivisión"].show_viewport = True; return rig
