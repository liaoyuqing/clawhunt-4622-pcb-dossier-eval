"""Requirement catalog for the PCB order-dossier eval set.

Every requirement item has a canonical id, a Chinese label, an allowed value
domain and four phrasings.  The phrasings are what makes difficulty A
("the same requirement written eight different ways") real: the pack builder
picks one phrasing per location, so a value is never spelled the same way
twice in the same pack.
"""

ITEMS = {
    "base_material": {
        "label": "板材",
        "values": ["FR-4", "FR-4 high Tg 170", "aluminum 1.0 W/mK", "Rogers 4350B"],
        "phrases": ["BASE MATERIAL: {v}", "Material: {v}", "Laminate {v}, UL 94V-0",
                    "base material per stack-up: {v}"],
    },
    "layer_count": {
        "label": "层数",
        "values": ["2", "4", "6", "8"],
        "words": {"2": "two", "4": "four", "6": "six", "8": "eight"},
        "phrases": ["Layer count: {v} layers", "Stack-up: {w} layers", "Layers: {v}L",
                    "{w}-layer construction"],
    },
    "board_thickness": {
        "label": "板厚",
        "values": ["1.0 mm", "1.2 mm", "1.6 mm", "2.0 mm"],
        "phrases": ["Board thickness: {v} +/-10%", "Thickness {v}",
                    "Finished thickness {v} (tolerance +/-0.1 mm)",
                    "board thickness {v} after plating"],
    },
    "copper_thickness": {
        "label": "铜厚",
        "values": ["1 oz", "2 oz", "1 oz outer / 0.5 oz inner"],
        "phrases": ["Copper weight: {v}", "Outer copper {v}", "Copper {v} finished",
                    "copper thickness {v}"],
    },
    "surface_finish": {
        "label": "表面处理",
        "values": ["lead-free HASL", "ENIG (1 u\" Au)", "OSP", "immersion tin"],
        "phrases": ["Surface finish: {v}", "Finish: {v}", "Surface treatment {v}",
                    "pad finish {v}"],
    },
    "mask_color": {
        "label": "阻焊颜色",
        "values": ["green", "blue", "black", "white", "red"],
        "phrases": ["Solder mask: {v}", "Mask colour {v}", "Solder mask colour {v} both sides",
                    "mask {v}"],
    },
    "legend_color": {
        "label": "字符颜色",
        "values": ["white", "black"],
        "phrases": ["Legend: {v}", "Silkscreen {v}", "Legend colour {v}", "silk {v}"],
    },
    "min_trace_width": {
        "label": "最小线宽",
        "values": ["4 mil", "5 mil", "6 mil", "8 mil"],
        "phrases": ["Min. trace width: {v}", "Minimum line width {v}", "Trace width {v} min",
                    "min track {v}"],
    },
    "min_trace_spacing": {
        "label": "最小线距",
        "values": ["4 mil", "5 mil", "6 mil", "8 mil"],
        "phrases": ["Min. trace spacing: {v}", "Minimum gap {v}", "Spacing {v} min",
                    "min space {v}"],
    },
    "min_drill": {
        "label": "最小孔径",
        "values": ["0.20 mm", "0.25 mm", "0.30 mm"],
        "phrases": ["Min. drill: {v}", "Smallest drill {v}", "Min hole size {v}",
                    "drill {v} min"],
    },
    "impedance": {
        "label": "阻抗控制",
        "values": ["single-ended 50 ohm +/-10%", "differential 90 ohm +/-10%",
                   "differential 100 ohm +/-10%"],
        "phrases": ["Impedance: {v}", "Controlled impedance {v}", "Impedance control {v}",
                    "impedance target {v}"],
    },
    "panelization": {
        "label": "拼板方式",
        "values": ["2 up V-cut", "4 up V-cut", "1 up (no panel)", "2 up routed"],
        "phrases": ["Panel: {v}", "Panelization {v}", "Delivery format {v}", "panel {v}"],
    },
    "lead_time": {
        "label": "交期",
        "values": ["7 working days", "10 working days", "15 working days"],
        "phrases": ["Lead time: {v}", "Delivery {v} after PO", "We need them in {v}",
                    "lead time {v}"],
    },
    "packaging": {
        "label": "包装方式",
        "values": ["vacuum + desiccant + humidity card", "bulk carton, 25 pcs/stack"],
        "phrases": ["Packaging: {v}", "Packing {v}", "Ship in {v}", "packaging {v}"],
    },
    "special_process": {
        "label": "特殊工艺",
        "values": ["castellated holes", "gold finger chamfer 45 deg", "blind/buried vias",
                   "carbon ink"],
        "phrases": ["Special process: {v}", "Requires {v}", "Special: {v}",
                    "process note {v}"],
    },
    "test_requirement": {
        "label": "测试要求",
        "values": ["flying probe 100%", "fixture test 100%", "no electrical test (sample only)"],
        "phrases": ["Electrical test: {v}", "Test requirement {v}", "We test with {v}",
                    "e-test {v}"],
    },
    "outline_tolerance": {
        "label": "外形公差",
        "values": ["+/-0.10 mm", "+/-0.15 mm"],
        "phrases": ["Outline tolerance: {v}", "Profile tolerance {v}",
                    "Routing tolerance {v}", "outline {v}"],
    },
    "solder_mask_bridge": {
        "label": "阻焊桥宽",
        "values": [">= 4 mil", ">= 5 mil"],
        "phrases": ["Solder mask bridge: {v}", "Mask dam {v}", "Web width {v}",
                    "mask bridge {v}"],
    },
    "via_fill": {
        "label": "过孔处理",
        "values": ["tented vias", "open vias", "via-in-pad filled + capped"],
        "phrases": ["Via treatment: {v}", "Vias {v}", "Vias: {v}", "via {v}"],
    },
}

ITEM_ORDER = list(ITEMS.keys())

ABSENT_CANDIDATES = ["packaging", "lead_time", "outline_tolerance", "solder_mask_bridge",
                     "test_requirement", "special_process", "via_fill"]

A_CANDIDATES = ["layer_count", "min_trace_width", "min_trace_spacing", "min_drill",
                "board_thickness", "mask_color", "surface_finish", "copper_thickness"]

B_CANDIDATES = ["min_drill", "board_thickness", "min_trace_width", "surface_finish",
                "copper_thickness", "mask_color", "legend_color"]

C_CANDIDATES = ["surface_finish", "lead_time", "impedance", "test_requirement",
                "copper_thickness", "min_trace_width"]

D_CANDIDATES = ["panelization", "surface_finish", "lead_time", "impedance",
                "copper_thickness", "solder_mask_bridge", "via_fill"]

# 30 packs: which difficulties are planted in which pack.
DIFFICULTY_PLAN = {
    "P01": ["A", "E"], "P02": ["A"], "P03": ["B"], "P04": ["C"], "P05": ["A", "E"],
    "P06": ["B"], "P07": ["C"], "P08": ["D"], "P09": ["A"], "P10": ["B", "E"],
    "P11": ["C"], "P12": ["D"], "P13": ["A"], "P14": ["B"], "P15": ["C"],
    "P16": ["D"], "P17": ["E"], "P18": ["A"], "P19": ["B"], "P20": ["C"],
    "P21": ["D"], "P22": ["A", "E"], "P23": ["B"], "P24": ["C"], "P25": ["D"],
    "P26": ["A", "E"], "P27": ["B"], "P28": ["C"], "P29": ["D"], "P30": ["D", "E"],
}

CUSTOMERS = [
    "Halcyon Instruments", "Kestrel Robotics", "Ardent Systems", "Northwind Labs",
    "Larkspur Controls", "Verity Metrology", "Orchard Dynamics", "Copperleaf Devices",
    "Marlin Sensors", "Sandpiper Avionics", "Blueharbor Medical", "Tessera Energy",
]

BOARDS = [
    ("motor control board", "MTR"), ("sensor interface board", "SNS"),
    ("LED driver module", "LED"), ("power distribution board", "PWR"),
    ("gateway main board", "GWY"), ("battery management board", "BMS"),
    ("RF front-end board", "RFE"), ("industrial IO board", "IIO"),
    ("panel display driver", "PDD"), ("charger control board", "CHG"),
]

SOURCE_KINDS = ["pcb", "dxf", "pdf", "png", "eml1", "eml2", "note"]

KIND_LABEL = {
    "pcb": "Altium PCB ASCII",
    "dxf": "CAD DXF",
    "pdf": "PDF 规格书",
    "png": "图纸截图",
    "eml1": "邮件 1",
    "eml2": "邮件 2",
    "note": "手写注释",
}


def phrase(item_id, value, idx):
    """Return one phrasing of one value, with the word form filled in."""
    item = ITEMS[item_id]
    tpl = item["phrases"][idx % len(item["phrases"])]
    word = item.get("words", {}).get(value, value)
    return tpl.format(v=value, w=word)
