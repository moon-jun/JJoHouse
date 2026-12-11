# 웹(WebGL)용 내보내기: danang.blend → ../danang.glb  (danang.html 이 불러서 걷기 · 모바일로 봄)
# 실행: blender --background danang.blend --python export_web.py
#  - 문: 경첩(hinge, 문 오브젝트 기준 좌표)과 탭하면 도는 각도(swing)를 사용자 속성으로 저장 → 블렌더에서 문을 옮겨도 같이 따라감
#        (속성이 없는 문만 아래 표로 채우고 .blend 저장)
#  - 내보낼 때만 (저장 안 함): 유리문을 한 짝씩 나눔, 사진 판 재질을 glTF 가 읽는 형태로, 물·사진·난간·방 이름 표시
import bpy, bmesh, math, os
from mathutils import Vector

O = bpy.data.objects
H = math.pi / 2
# 경첩 (블렌더 x, y) · 지금 상태에서 탭했을 때 도는 각도 (three.js y축, + = 위에서 봐서 반시계)
DOORS = {'문': (-2.80, 7.195, -H), '문.001': (-2.465, 5.35, H), '문.004': (4.80, 6.615, H), '문.005': (-2.20, 6.35, -H),
         '문.006': (-4.40, 6.35, -H), '문.007': (4.40, 6.35, H), '왼쪽방 문': (2.005, 6.30, H), '정면방 화장실 문': (-5.95, 5.35, H)}
new = [n for n, (x, y, s) in DOORS.items() if n in O and 'swing' not in O[n]]
for n in new:
    o = O[n]; x, y, s = DOORS[n]
    o['hinge'] = list(o.matrix_world.inverted() @ Vector((x, y, o.matrix_world.translation.z))); o['swing'] = s
if new: bpy.ops.wm.save_mainfile(); print('문 경첩 저장:', new)

# ---------- 여기부터는 내보내기용 임시 변경 ----------
def world(o): return [o.matrix_world @ v.co for v in o.data.vertices]
# 유리문 = 문짝 두 개가 한 오브젝트 → 가운데에서 나눔. 경첩: 닫힌 짝은 바깥 끝, 열린 짝(집 안쪽 +y 로 김)은 벽 쪽 끝
for o in [o for o in O if o.type == 'MESH' and o.name.startswith('유리문') and o.visible_get()]:
    cx = sum((min(p.x for p in world(o)), max(p.x for p in world(o)))) / 2
    for side in (-1, 1):
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if ((o.matrix_world @ f.calc_center_median()).x - cx) * side < 0], context='FACES')
        me = bpy.data.meshes.new(o.data.name); bm.to_mesh(me); bm.free()
        for m in o.data.materials: me.materials.append(m)   # 새 메시엔 재질 칸이 비어 있음 (없으면 웹에서 까맣게 나옴)
        leaf = O.new(f'{o.name} {"왼" if side < 0 else "오른"}짝', me); leaf.matrix_world = o.matrix_world
        for c in o.users_collection: c.objects.link(leaf)
        w = world(leaf); x0, x1, y0, y1 = min(p.x for p in w), max(p.x for p in w), min(p.y for p in w), max(p.y for p in w)
        opened = y1 - y0 > x1 - x0
        hinge = Vector(((x0 + x1) / 2, y0, 0) if opened else (x0 if side < 0 else x1, (y0 + y1) / 2, 0))
        leaf['hinge'] = list(leaf.matrix_world.inverted() @ hinge); leaf['swing'] = side * H if opened else -side * H
        leaf['pair'] = o.name                               # 한 짝을 탭하면 두 짝이 같이 열림
    o.hide_set(True)
# 사진 판: 발광+투명 혼합 → 원리 BSDF(색·알파 = 사진). 웹에서는 조명 안 받는 재질로 다시 바꿔 씀
for m in bpy.data.materials:
    if m.name.startswith('사진:') and m.node_tree:
        nt = m.node_tree; tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.links.new(tex.outputs['Color'], b.inputs['Base Color']); nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha']); nt.links.new(b.outputs[0], out.inputs['Surface'])
for o in O:
    if o.type != 'MESH': continue
    o['zone'] = o.users_collection[0].name               # 화면 왼쪽 위에 보여줄 방 이름 (밟고 선 바닥의 컬렉션)
    if o.name.startswith('사진:'): o['web'] = 'card'
    elif o.name == '물체': o['web'] = 'water'
    elif '난간' in o.name: o['web'] = 'rail'
    elif o.name.startswith('충돌'): o['web'] = 'block'          # 웹에서 안 보이는 충돌 상자 (풀 · 라군 물 위, 다리 옆)

out = os.path.normpath(os.path.join(os.path.dirname(bpy.data.filepath), '..', 'danang.glb'))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_visible=True, export_extras=True,
                          export_lights=False, export_cameras=False, export_yup=True, export_apply=True)
print('내보냄:', out, round(os.path.getsize(out) / 1e6, 2), 'MB')
