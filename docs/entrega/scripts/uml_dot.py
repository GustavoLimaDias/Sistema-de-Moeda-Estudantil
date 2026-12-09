"""Helpers que geram diagramas UML em Graphviz (DOT) com o mesmo estilo da Release 2.

Usado por gerar_diagramas_lab05.py. Três tipos de diagrama:
  * estados   – diagrama de máquina de estados (UML 2)
  * visao     – diagrama de visão geral com raias (participantes), atividades, decisões e refs
  * classes   – diagrama de classes do padrão aplicado e sua integração com a arquitetura
"""
import html
import pathlib
import subprocess

AZUL = "#2F5597"
AZUL_CLARO = "#EEF3FB"
CINZA = "#404040"
LARANJA = "#B26A00"
LARANJA_CLARO = "#FFF4E0"
VERDE = "#2E7D32"
VERDE_CLARO = "#EAF5EA"
VERMELHO = "#B3261E"
VERMELHO_CLARO = "#FCEBEA"
NOTA = "#FFFDE7"
NOTA_BORDA = "#C9B458"
FONTE = "Helvetica"


def e(txt: str) -> str:
    """Escapa texto para rótulos HTML do Graphviz, preservando quebras de linha."""
    return "<BR/>".join(html.escape(p) for p in txt.split("\n"))


def e_left(txt: str) -> str:
    return '<BR ALIGN="LEFT"/>'.join(html.escape(p) for p in txt.split("\n")) + '<BR ALIGN="LEFT"/>'


def cabecalho(nome: str, tipo: str, titulo: str, rankdir: str = "TB", extra: str = "") -> list[str]:
    return [
        f"// {titulo} – Sistema de Moeda Estudantil, Release 3 (Lab05S01)",
        f"// Gerado por docs/entrega/scripts/gerar_diagramas_lab05.py",
        f"digraph {nome} {{",
        f'  graph [fontname="{FONTE}", fontsize=13, rankdir={rankdir}, pad=0.3, newrank=true, compound=true {extra}];',
        f'  node  [fontname="{FONTE}", fontsize=12];',
        f'  edge  [fontname="{FONTE}", fontsize=10.5, color="{CINZA}", fontcolor="#1B2333", arrowsize=0.7];',
        f"  subgraph cluster_frame {{",
        f'    label=<<TABLE BORDER="0" CELLPADDING="2"><TR><TD BORDER="1" SIDES="RB" COLOR="{AZUL}"><B> {tipo} </B></TD>'
        f'<TD ALIGN="LEFT"><B>  {e(titulo)}</B></TD></TR></TABLE>>;',
        f'    labeljust=l; color="{AZUL}"; penwidth=1.4; margin=18;',
    ]


def renderizar(dot_path: pathlib.Path, linhas: list[str]) -> pathlib.Path:
    dot_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    png = dot_path.with_suffix(".png")
    subprocess.run(["dot", "-Tpng", "-Gdpi=150", str(dot_path), "-o", str(png)], check=True)
    return png


# ---------------------------------------------------------------- máquina de estados

def estado(nid: str, nome: str, atividades: str = "", cor: str = AZUL, fundo: str = AZUL_CLARO) -> str:
    corpo = ""
    if atividades:
        corpo = f'<HR/><TR><TD ALIGN="LEFT" BALIGN="LEFT"><FONT POINT-SIZE="10.5">{e_left(atividades)}</FONT></TD></TR>'
    return (f'    {nid} [shape=plaintext, label=<<TABLE BORDER="1" STYLE="ROUNDED" CELLBORDER="0" CELLSPACING="0" '
            f'CELLPADDING="6" COLOR="{cor}" BGCOLOR="{fundo}"><TR><TD><B>{e(nome)}</B></TD></TR>{corpo}</TABLE>>];')


def inicial(nid: str) -> str:
    return f'    {nid} [shape=circle, style=filled, fillcolor="#1B2333", color="#1B2333", width=0.22, label="", fixedsize=true];'


def final(nid: str) -> str:
    return (f'    {nid} [shape=doublecircle, style=filled, fillcolor="#1B2333", color="#1B2333", width=0.17, '
            f'label="", fixedsize=true];')


def escolha(nid: str) -> str:
    return (f'    {nid} [shape=diamond, style=filled, fillcolor="#FFFFFF", color="{CINZA}", width=0.34, height=0.34, '
            f'label="", fixedsize=true];')


def nota(nid: str, texto: str, largura: int = 0) -> str:
    w = f' WIDTH="{largura}"' if largura else ""
    return (f'    {nid} [shape=note, style=filled, fillcolor="{NOTA}", color="{NOTA_BORDA}", fontsize=10.5, '
            f'label=<<TABLE BORDER="0" CELLPADDING="2"><TR><TD ALIGN="LEFT" BALIGN="LEFT"{w}>{e_left(texto)}</TD></TR></TABLE>>];')


def transicao(a: str, b: str, rotulo: str = "", extra: str = "") -> str:
    lab = f' xlabel=<{e_left(rotulo)}>' if rotulo else ""
    sep = ", " if lab and extra else ""
    attrs = f"[{lab.strip()}{sep}{extra}]" if (lab or extra) else ""
    return f"    {a} -> {b} {attrs};"


def rotulo_aresta(a: str, b: str, rotulo: str, extra: str = "") -> str:
    """Rótulo posicionado no meio da aresta (label), melhor para diagramas de estado."""
    ex = (", " + extra) if extra else ""
    return f'    {a} -> {b} [label=<{e_left(rotulo)}>{ex}];'


# ---------------------------------------------------------------- visão geral com raias

def visao_geral(nome: str, titulo: str, raias: list[tuple[str, str]], nos: list[dict], arestas: list[tuple],
                notas: list[tuple] | None = None) -> list[str]:
    """raias: [(id, título)]; nos: dict(id, raia, linha, tipo, texto); arestas: (a, b, rótulo[, extra]).

    tipo: inicio, fim, fluxo_fim, acao, ref, decisao, erro, sinal
    """
    L = cabecalho(nome, "sd", titulo, extra=', nodesep=0.35, ranksep=0.34, splines=spline')
    max_linha = max(n["linha"] for n in nos) + 1
    por_raia: dict[str, list[dict]] = {r: [] for r, _ in raias}
    for n in nos:
        por_raia[n["raia"]].append(n)
    cores = ["#F7F9FC", "#FFFFFF"]
    for i, (rid, rtit) in enumerate(raias):
        L.append(f"    subgraph cluster_{rid} {{")
        L.append(f'      label=<<B>{e(rtit)}</B>>; labelloc=t; style="filled"; fillcolor="{cores[i % 2]}"; '
                 f'color="#9FB3D1"; penwidth=1; margin=10; fontsize=12.5;')
        L.append(f'      top_{rid} [shape=point, style=invis, width=0.01];')
        L.append(f'      bot_{rid} [shape=point, style=invis, width=0.01];')
        for n in sorted(por_raia[rid], key=lambda x: x["linha"]):
            L.append("  " + _no_visao(n))
        L.append("    }")
    # alinha as raias: topo e base no mesmo nível, ordem esquerda→direita
    L.append("    { rank=same; " + " ".join(f"top_{r}" for r, _ in raias) + " }")
    L.append("    { rank=same; " + " ".join(f"bot_{r}" for r, _ in raias) + " }")
    for (r1, _), (r2, _) in zip(raias, raias[1:]):
        L.append(f"    top_{r1} -> top_{r2} [style=invis, weight=10];")
        L.append(f"    bot_{r1} -> bot_{r2} [style=invis, weight=10];")
    # linhas (rank) comuns às raias
    linhas: dict[int, list[str]] = {}
    for n in nos:
        linhas.setdefault(n["linha"], []).append(n["id"])
    for ln, ids in sorted(linhas.items()):
        L.append(f"    {{ rank=same; {' '.join(ids)} }}")
    # coluna vertical invisível em cada raia (mantém a raia em pé)
    for rid, _ in raias:
        seq = [f"top_{rid}"] + [n["id"] for n in sorted(por_raia[rid], key=lambda x: x["linha"])] + [f"bot_{rid}"]
        for a, b in zip(seq, seq[1:]):
            L.append(f"    {a} -> {b} [style=invis, weight=4];")
    for a in arestas:
        origem, destino, rot = a[0], a[1], a[2]
        extra = a[3] if len(a) > 3 else ""
        attrs = []
        if rot:
            attrs.append(f"xlabel=<{e(rot)}>")
        if extra:
            attrs.append(extra)
        L.append(f"    {origem} -> {destino} [{', '.join(attrs)}];" if attrs else f"    {origem} -> {destino};")
    for nid, ancora, texto in (notas or []):
        L.append(nota(nid, texto))
        L.append(f"    {nid} -> {ancora} [style=dashed, arrowhead=none, color=\"{NOTA_BORDA}\", constraint=false];")
    L.append("  }")
    L.append("}")
    _ = max_linha
    return L


def _no_visao(n: dict) -> str:
    nid, t, txt = n["id"], n["tipo"], n.get("texto", "")
    if t == "inicio":
        return inicial(nid)
    if t == "fim":
        return final(nid)
    if t == "fluxo_fim":
        return (f'    {nid} [shape=circle, style=filled, fillcolor="#FFFFFF", color="#1B2333", width=0.2, '
                f'fixedsize=true, label="✕", fontsize=11];')
    if t == "decisao":
        lab = f', xlabel=<<FONT POINT-SIZE="10">{e(txt)}</FONT>>' if txt else ""
        return (f'    {nid} [shape=diamond, style=filled, fillcolor="#FFFFFF", color="{CINZA}", width=0.34, '
                f'height=0.34, label="", fixedsize=true{lab}];')
    if t == "ref":
        return (f'    {nid} [shape=plaintext, label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" '
                f'COLOR="{LARANJA}" BGCOLOR="{LARANJA_CLARO}"><TR><TD ALIGN="LEFT" BORDER="1" SIDES="RB" '
                f'COLOR="{LARANJA}"><B>ref</B></TD><TD WIDTH="10"></TD></TR><TR><TD COLSPAN="2" CELLPADDING="6">'
                f'{e(txt)}</TD></TR></TABLE>>];')
    cor, fundo = AZUL, AZUL_CLARO
    if t == "erro":
        cor, fundo = VERMELHO, VERMELHO_CLARO
    elif t == "ok":
        cor, fundo = VERDE, VERDE_CLARO
    elif t == "sinal":
        return (f'    {nid} [shape=cds, style=filled, fillcolor="{LARANJA_CLARO}", color="{LARANJA}", fontsize=11, '
                f'label=<{e(txt)}>];')
    return (f'    {nid} [shape=box, style="rounded,filled", fillcolor="{fundo}", color="{cor}", fontsize=11, '
            f'margin="0.12,0.06", label=<{e(txt)}>];')


# ---------------------------------------------------------------- classes

ESTILOS_CLASSE = {
    "novo": ("#2F5597", "#EEF3FB", "#2F5597"),
    "existente": ("#6B7280", "#F3F4F6", "#4B5563"),
    "alterado": ("#B26A00", "#FFF4E0", "#B26A00"),
}


def classe(nid: str, nome: str, attrs: str = "", metodos: str = "", estereotipo: str = "",
           abstrata: bool = False, tipo: str = "novo") -> str:
    borda, fundo, cab = ESTILOS_CLASSE[tipo]
    est = f'<FONT POINT-SIZE="9.5">«{html.escape(estereotipo)}»</FONT><BR/>' if estereotipo else ""
    nm = f"<I>{html.escape(nome)}</I>" if abstrata else html.escape(nome)
    linhas = [f'<TR><TD BGCOLOR="{fundo}">{est}<B><FONT COLOR="{cab}">{nm}</FONT></B></TD></TR>']
    if attrs is not None:
        linhas.append(f'<HR/><TR><TD ALIGN="LEFT" BALIGN="LEFT"><FONT POINT-SIZE="10">{e_left(attrs) if attrs else " "}</FONT></TD></TR>')
    if metodos is not None:
        linhas.append(f'<HR/><TR><TD ALIGN="LEFT" BALIGN="LEFT"><FONT POINT-SIZE="10">{e_left(metodos) if metodos else " "}</FONT></TD></TR>')
    return (f'    {nid} [shape=plaintext, label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" '
            f'COLOR="{borda}" BGCOLOR="#FFFFFF">{"".join(linhas)}</TABLE>>];')


def heranca(filho: str, pai: str, extra: str = "") -> str:
    return f'    {filho} -> {pai} [arrowhead=empty, arrowsize=1.0{", " + extra if extra else ""}];'


def realizacao(impl: str, interface: str, extra: str = "") -> str:
    return f'    {impl} -> {interface} [arrowhead=empty, style=dashed, arrowsize=1.0{", " + extra if extra else ""}];'


def associacao(a: str, b: str, rotulo: str = "", mult: str = "", extra: str = "") -> str:
    ps = []
    if rotulo:
        ps.append(f"label=<{e(rotulo)}>")
    if mult:
        ps.append(f'headlabel="{mult}", labeldistance=1.6')
    ps.append("arrowhead=vee")
    if extra:
        ps.append(extra)
    return f"    {a} -> {b} [{', '.join(ps)}];"


def dependencia(a: str, b: str, rotulo: str = "", extra: str = "") -> str:
    lab = f", label=<{e(rotulo)}>" if rotulo else ""
    return f'    {a} -> {b} [style=dashed, arrowhead=vee{lab}{", " + extra if extra else ""}];'


def composicao(todo: str, parte: str, rotulo: str = "", mult: str = "", extra: str = "") -> str:
    ps = ["dir=both", "arrowtail=diamond", "arrowhead=vee"]
    if rotulo:
        ps.append(f"label=<{e(rotulo)}>")
    if mult:
        ps.append(f'headlabel="{mult}", labeldistance=1.6')
    if extra:
        ps.append(extra)
    return f"    {todo} -> {parte} [{', '.join(ps)}];"


def legenda_classes(nid: str = "legenda") -> str:
    itens = []
    for chave, rot in (("novo", "nova na Release 3"), ("alterado", "existente, alterada"), ("existente", "existente, sem alteração")):
        borda, fundo, _ = ESTILOS_CLASSE[chave]
        itens.append(f'<TR><TD BGCOLOR="{fundo}" BORDER="1" COLOR="{borda}" WIDTH="18"> </TD><TD ALIGN="LEFT">{rot}</TD></TR>')
    return (f'    {nid} [shape=plaintext, fontsize=10, label=<<TABLE BORDER="1" COLOR="#9FB3D1" CELLBORDER="0" '
            f'CELLSPACING="3" CELLPADDING="2"><TR><TD COLSPAN="2"><B>Legenda</B></TD></TR>{"".join(itens)}</TABLE>>];')
