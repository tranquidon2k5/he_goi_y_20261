"""Sinh sơ đồ ERD và sơ đồ thực thể – liên kết từ schema trong backend/app/models.py (đen trắng, không chú giải).

    python docs/data/build_erd.py docs/data/erd.drawio            # đủ bảng, 2 trang
    python docs/data/build_erd.py docs/data --report              # bản báo cáo: bỏ bảng phục vụ học liên tục,
                                                                  # ra erd_vat_ly.drawio và erd_khai_niem.drawio
    "%LOCALAPPDATA%/Programs/draw.io/draw.io.exe" -x -f png -s 2 -b 24 -o docs/data/erd_vat_ly.png docs/data/erd_vat_ly.drawio
"""
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

OUT = sys.argv[1]
REPORT = "--report" in sys.argv
CL_TABLES = {"events", "model_versions", "id_sequences"}  # bảng phục vụ học liên tục và vận hành

KW, NW, TW = 44, 136, 100
W = KW + NW + TW
HEAD, ROW = 30, 26

# (tên bảng, x, y, [(khóa, cột, kiểu)])
TABLES = [
    ("user_genres", 40, 40, [
        ("PK,FK", "user_id", "BIGINT"),
        ("PK", "genre", "VARCHAR(50)"),
    ]),
    ("users", 380, 40, [
        ("PK", "id", "BIGINT"),
        ("UK", "email", "VARCHAR(255)"),
        ("", "password_hash", "VARCHAR(255)"),
        ("", "display_name", "VARCHAR(100)"),
        ("", "is_admin", "BOOLEAN"),
        ("", "onboarded", "BOOLEAN"),
        ("", "created_at", "BIGINT"),
    ]),
    ("watchlist", 760, 40, [
        ("PK,FK", "user_id", "BIGINT"),
        ("PK,FK", "movie_id", "INT"),
        ("", "timestamp", "BIGINT"),
    ]),
    ("not_interested", 760, 190, [
        ("PK,FK", "user_id", "BIGINT"),
        ("PK,FK", "movie_id", "INT"),
        ("", "timestamp", "BIGINT"),
    ]),
    ("watched", 760, 340, [
        ("PK,FK", "user_id", "BIGINT"),
        ("PK,FK", "movie_id", "INT"),
        ("", "timestamp", "BIGINT"),
    ]),
    ("ratings", 760, 490, [
        ("PK", "user_id", "BIGINT"),
        ("PK,FK", "movie_id", "INT"),
        ("", "rating", "FLOAT"),
        ("", "timestamp", "BIGINT"),
        ("", "source", "VARCHAR(20)"),
    ]),
    ("tags", 760, 692, [
        ("PK", "id", "INT"),
        ("", "user_id", "BIGINT"),
        ("FK", "movie_id", "INT"),
        ("", "tag", "VARCHAR(255)"),
        ("", "timestamp", "BIGINT"),
        ("", "source", "VARCHAR(20)"),
    ]),
    ("events", 760, 920, [
        ("PK", "event_id", "VARCHAR(64)"),
        ("", "user_id", "BIGINT"),
        ("", "session_id", "VARCHAR(64)"),
        ("", "type", "VARCHAR(40)"),
        ("", "timestamp", "BIGINT"),
        ("", "movie_id", "INT"),
        ("", "request_id", "VARCHAR(64)"),
        ("", "model_version", "VARCHAR(50)"),
        ("", "payload", "JSON"),
    ]),
    ("movies", 1140, 40, [
        ("PK", "id", "INT"),
        ("", "title", "VARCHAR(500)"),
        ("", "genres", "VARCHAR(300)"),
        ("", "year", "INT"),
        ("", "imdb_id", "VARCHAR(20)"),
        ("", "tmdb_id", "INT"),
        ("", "overview", "TEXT"),
        ("", "poster_path", "VARCHAR(200)"),
        ("", "backdrop_path", "VARCHAR(200)"),
        ("", "trailer_key", "VARCHAR(50)"),
        ("", "runtime", "INT"),
        ("", "directors", "VARCHAR(500)"),
        ("", "cast", "VARCHAR(1000)"),
        ("", "rating_avg", "FLOAT"),
        ("", "rating_count", "INT"),
        ("", "recent_count", "INT"),
        ("", "source", "VARCHAR(20)"),
        ("", "added_at", "BIGINT"),
    ]),
    ("model_versions", 380, 920, [
        ("PK", "id", "INT"),
        ("UK", "version", "VARCHAR(50)"),
        ("", "recommender", "VARCHAR(100)"),
        ("", "kind", "VARCHAR(20)"),
        ("", "status", "VARCHAR(20)"),
        ("", "metrics", "JSON"),
        ("", "config", "JSON"),
        ("", "data_info", "JSON"),
        ("", "notes", "TEXT"),
        ("", "created_at", "BIGINT"),
        ("", "deployed_at", "BIGINT"),
    ]),
    ("id_sequences", 1520, 40, [
        ("PK", "name", "VARCHAR(50)"),
        ("", "value", "BIGINT"),
    ]),
]

# (bảng cha, cột, bảng con, cột, FK thật?)
EDGES = [
    ("users", "id", "user_genres", "user_id", True),
    ("users", "id", "watchlist", "user_id", True),
    ("users", "id", "not_interested", "user_id", True),
    ("users", "id", "watched", "user_id", True),
    ("users", "id", "ratings", "user_id", False),
    ("users", "id", "tags", "user_id", False),
    ("users", "id", "events", "user_id", False),
    ("movies", "id", "watchlist", "movie_id", True),
    ("movies", "id", "not_interested", "movie_id", True),
    ("movies", "id", "watched", "movie_id", True),
    ("movies", "id", "ratings", "movie_id", True),
    ("movies", "id", "tags", "movie_id", True),
    ("movies", "id", "events", "movie_id", False),
    ("model_versions", "version", "events", "model_version", False),
]
if REPORT:
    TABLES = [t for t in TABLES if t[0] not in CL_TABLES]
    EDGES = [e for e in EDGES if e[0] not in CL_TABLES and e[2] not in CL_TABLES]

BW = "strokeColor=#000000;fontColor=#000000;"
T_STYLE = ("shape=table;startSize=30;container=1;collapsible=0;childLayout=tableLayout;fixedRows=1;"
           "rowLines=0;fontStyle=1;align=center;resizeLast=1;html=1;fillColor=#FFFFFF;" + BW)
R_STYLE = ("shape=tableRow;horizontal=0;startSize=0;swimlaneHead=0;swimlaneBody=0;fillColor=none;"
           "collapsible=0;dropTarget=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;"
           "top=0;left=0;right=0;bottom={b};html=1;" + BW)
C_STYLE = ("shape=partialRectangle;connectable=0;fillColor=none;top=0;left=0;bottom=0;right=0;"
           "overflow=hidden;whiteSpace=wrap;html=1;align={a};spacingLeft=6;fontStyle={f};" + BW)
E_STYLE = ("edgeStyle=entityRelationEdgeStyle;html=1;endFill=0;startFill=0;"
           "startArrow={s};endArrow=ERmany;dashed={d};" + BW)

cells, row_id = [], {}


def cell(id_, value, style, parent, x, y, w, h, vertex=True):
    cells.append(f'<mxCell id="{id_}" value={quoteattr(value)} style={quoteattr(style)} '
                 f'{"vertex" if vertex else "edge"}="1" parent="{parent}">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


for name, x, y, cols in TABLES:
    tid = f"t_{name}"
    cell(tid, name, T_STYLE, "1", x, y, W, HEAD + ROW * len(cols))
    last_pk = max((i for i, c in enumerate(cols) if "PK" in c[0]), default=-1)
    for i, (key, col, typ) in enumerate(cols):
        rid = f"r_{name}_{col}"
        row_id[(name, col)] = rid
        cell(rid, "", R_STYLE.format(b=1 if i == last_pk else 0), tid, 0, HEAD + ROW * i, W, ROW)
        pk = 1 if "PK" in key else 0
        cell(f"{rid}_k", key, C_STYLE.format(a="center", f=1), rid, 0, 0, KW, ROW)
        cell(f"{rid}_n", col, C_STYLE.format(a="left", f=pk), rid, KW, 0, NW, ROW)
        cell(f"{rid}_t", typ, C_STYLE.format(a="left", f=0), rid, KW + NW, 0, TW, ROW)

for i, (pt, pc, ct, cc, real) in enumerate(EDGES):
    style = E_STYLE.format(s="ERmandOne" if real else "ERzeroToOne", d=0 if real else 1)
    cells.append(f'<mxCell id="e{i}" style={quoteattr(style)} edge="1" parent="1" '
                 f'source="{row_id[(pt, pc)]}" target="{row_id[(ct, cc)]}">'
                 f'<mxGeometry relative="1" as="geometry"/></mxCell>')

erd_cells = cells

# ---------------- Trang 2: sơ đồ thực thể – liên kết (Chen) ----------------
import math

cells = []
boxes = {}  # id -> (cx, cy, w, h) để kiểm tra chồng lấn
links = []  # (id1, id2)

ENT_STYLE = "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;fontStyle=1;fontSize=17;" + BW
REL_STYLE = "rhombus;whiteSpace=wrap;html=1;fillColor=#FFFFFF;fontSize=15;" + BW
ATT_STYLE = "ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;fontSize=15;" + BW
LINE_STYLE = "endArrow=none;html=1;fontSize=16;labelBackgroundColor=#FFFFFF;" + BW
AW, AH = 136, 40


def node(id_, label, style, cx, cy, w, h):
    boxes[id_] = (cx, cy, w, h)
    cell(id_, label, style, "1", round(cx - w / 2), round(cy - h / 2), w, h)


def line(a, b, label=""):
    links.append((a, b))
    cells.append(f'<mxCell id="l_{a}_{b}" value={quoteattr(label)} style={quoteattr(LINE_STYLE)} edge="1" '
                 f'parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')


def attr_style(kind):
    s = ATT_STYLE
    if kind == "key":
        s += "fontStyle=4;"
    elif kind == "multi":
        s = s.replace("ellipse;", "shape=doubleEllipse;")
    elif kind == "derived":
        s += "dashed=1;"
    return s


def ring(owner, attrs, a0, a1, r_in, r_out=None):
    """Đặt thuộc tính trên cung tròn quanh owner, so le hai bán kính nếu có r_out."""
    cx, cy, _, _ = boxes[owner]
    n = len(attrs)
    for i, (name, kind) in enumerate(attrs):
        a = math.radians(a0 + (a1 - a0) * (i / (n - 1) if n > 1 else 0.5))
        r = r_in if (r_out is None or i % 2 == 0) else r_out
        aid = f"a_{owner}_{name}"
        node(aid, name, attr_style(kind), cx + r * math.cos(a), cy + r * math.sin(a), AW, AH)
        line(owner, aid)


def row(owner, attrs, dy):
    cx, cy, _, _ = boxes[owner]
    n = len(attrs)
    for i, (name, kind) in enumerate(attrs):
        aid = f"a_{owner}_{name}"
        node(aid, name, attr_style(kind), cx + (i - (n - 1) / 2) * (AW + 16), cy + dy, AW, AH)
        line(owner, aid)


EW, EH, RW, RH = 160, 60, 180, 80
node("USER", "USER", ENT_STYLE, 400, 800, EW, EH)
node("MOVIE", "MOVIE", ENT_STYLE, 1840, 800, EW, EH)
if not REPORT:
    node("EVENT", "EVENT", ENT_STYLE, 1120, 1900, EW, EH)
    node("MODEL_VERSION", "MODEL_VERSION", ENT_STYLE, 1120, 2400, EW + 20, EH)

ring("USER", [("id", "key"), ("email", ""), ("password_hash", ""), ("display_name", ""),
              ("is_admin", ""), ("onboarded", ""), ("created_at", ""), ("genres", "multi")],
     115, 245, 250, 380)
ring("MOVIE", [("id", "key"), ("title", ""), ("genres", "multi"), ("year", ""), ("imdb_id", ""),
               ("tmdb_id", ""), ("overview", ""), ("poster_path", ""), ("backdrop_path", ""),
               ("trailer_key", ""), ("runtime", ""), ("directors", ""), ("cast", ""),
               ("rating_avg", "derived"), ("rating_count", "derived"), ("recent_count", "derived"),
               ("source", ""), ("added_at", "")],
     -90, 90, 500, 680)
if not REPORT:
    ring("EVENT", [("event_id", "key"), ("session_id", ""), ("type", "")], 155, 205, 300)
    ring("EVENT", [("timestamp", ""), ("request_id", ""), ("payload", "")], -25, 25, 300)
    ring("MODEL_VERSION", [("id", "key"), ("version", ""), ("recommender", ""), ("kind", ""), ("status", ""),
                           ("metrics", ""), ("config", ""), ("data_info", ""), ("notes", ""),
                           ("created_at", ""), ("deployed_at", "")],
         10, 170, 270, 400)

# liên kết N–M giữa USER và MOVIE, thuộc tính đặt thành hàng phía trên hình thoi
MN = [("rates", [("rating", ""), ("timestamp", ""), ("source", "")]),
      ("tags", [("tag", ""), ("timestamp", ""), ("source", "")]),
      ("watchlist", [("timestamp", "")]),
      ("not_interested", [("timestamp", "")]),
      ("watched", [("timestamp", "")])]
for i, (rel, attrs) in enumerate(MN):
    rid = f"R_{rel}"
    node(rid, rel, REL_STYLE, 1120, 200 + i * 300, RW, RH)
    line("USER", rid, "M")
    line(rid, "MOVIE", "N")
    row(rid, attrs, -88)

for rel, ent, cx, cy in [] if REPORT else [("performs", "USER", 900, 1650), ("about", "MOVIE", 1340, 1650),
                                           ("served_by", "MODEL_VERSION", 1120, 2160)]:
    rid = f"R_{rel}"
    node(rid, rel, REL_STYLE, cx, cy, RW, RH)
    line(ent, rid, "1")
    line(rid, "EVENT", "N")


def rect(b, pad=0):
    cx, cy, w, h = b
    return cx - w / 2 - pad, cy - h / 2 - pad, cx + w / 2 + pad, cy + h / 2 + pad


def seg_hits(p, q, r):
    # cắt đoạn pq với hình chữ nhật r bằng lấy mẫu dày
    for k in range(1, 200):
        t = k / 200
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if r[0] < x < r[2] and r[1] < y < r[3]:
            return True
    return False


problems = []
ids = list(boxes)
for i, a in enumerate(ids):
    for b in ids[i + 1:]:
        ra, rb = rect(boxes[a], 4), rect(boxes[b], 4)
        if ra[0] < rb[2] and rb[0] < ra[2] and ra[1] < rb[3] and rb[1] < ra[3]:
            problems.append(f"overlap {a} / {b}")
for a, b in links:
    p, q = boxes[a][:2], boxes[b][:2]
    for o in ids:
        if o not in (a, b) and seg_hits(p, q, rect(boxes[o], -4)):
            problems.append(f"line {a}-{b} crosses {o}")
print("\n".join(problems) or "no problems")

chen_cells = cells


def diagram(id_, name, body):
    return (f'<diagram id="{id_}" name="{name}">\n'
            '<mxGraphModel dx="1600" dy="1200" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
            'arrows="1" fold="1" page="0" pageScale="1" pageWidth="1920" pageHeight="1400" math="0" shadow="0">\n'
            '<root>\n<mxCell id="0"/>\n<mxCell id="1" parent="0"/>\n'
            + "\n".join(body) + "\n</root>\n</mxGraphModel>\n</diagram>\n")


def mxfile(*pages):
    return '<mxfile host="app.diagrams.net">\n' + "".join(pages) + "</mxfile>\n"


if REPORT:
    out = Path(OUT)
    (out / "erd_vat_ly.drawio").write_text(mxfile(diagram("erd", "ERD", erd_cells)), encoding="utf-8")
    (out / "erd_khai_niem.drawio").write_text(mxfile(diagram("entity", "Thực thể", chen_cells)), encoding="utf-8")
else:
    Path(OUT).write_text(mxfile(diagram("erd", "ERD", erd_cells), diagram("entity", "Thực thể", chen_cells)),
                         encoding="utf-8")
print("ok")
