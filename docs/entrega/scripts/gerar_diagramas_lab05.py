"""Gera os diagramas da entrega Lab05S01 (Release 3) em docs/uml/release3 (.dot + .png).

Uso: python docs/entrega/scripts/gerar_diagramas_lab05.py .
Requer Graphviz (dot) no PATH.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from uml_dot import *  # noqa: E402,F403

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT = root / "docs/uml/release3"
OUT.mkdir(parents=True, exist_ok=True)
gerados = []


def salvar(pasta: str, nome: str, linhas: list[str]):
    d = OUT / pasta
    d.mkdir(parents=True, exist_ok=True)
    gerados.append(renderizar(d / f"{nome}.dot", linhas))


# =====================================================================================
# F1 – Controle do ciclo de vida dos resgates (enunciado 2.3) – padrão State
# =====================================================================================

def f1_estados():
    L = cabecalho("EstadosResgate", "stm", "ResgateVantagem – ciclo de vida do resgate",
                  extra=', nodesep=0.9, ranksep=0.75, splines=true')
    L += [
        inicial("ini"),
        estado("sol", "Solicitado",
               "entry / debitar o custo do saldo do aluno\nentry / registrar dataSolicitacao"),
        estado("agu", "Aguardando utilização",
               "entry / gerar código único e documento de resgate (F2)\n"
               "entry / dataExpiracao = hoje + prazoValidadeCupom\n"
               "entry / enviar emails ao aluno e à empresa"),
        estado("con", "Confirmado", "entry / registrar dataConfirmacao\nentry / notificar aluno",
               cor=VERDE, fundo=VERDE_CLARO),
        estado("can", "Cancelado",
               "entry / estornar o custo ao aluno (operação\n            compensatória – F3)\n"
               "entry / registrar dataCancelamento e motivo\nentry / emails de cancelamento",
               cor=VERMELHO, fundo=VERMELHO_CLARO),
        estado("exp", "Expirado",
               "entry / registrar dataExpiracao efetiva\nentry / email de expiração ao aluno\n"
               "(moedas não devolvidas: regra de uso\n configurável em Configurações)",
               cor=LARANJA, fundo=LARANJA_CLARO),
        final("fim_con"), final("fim_can"), final("fim_exp"),
        rotulo_aresta("ini", "sol", "resgatar(aluno, vantagem)\n[vantagem ativa ∧ saldo ≥ custo]"),
        rotulo_aresta("sol", "agu", "emitirCupom()\n[documento emitido]"),
        rotulo_aresta("sol", "can", "falhaNaEmissao"),
        rotulo_aresta("agu", "con", "confirmar(empresa)\n[empresa dona da vantagem\n ∧ hoje ≤ dataExpiracao]"),
        rotulo_aresta("agu", "can", "cancelar(solicitante, motivo)\n[aluno dono ∨ empresa dona\n ∨ administrador]"),
        rotulo_aresta("agu", "exp", "when(hoje > dataExpiracao)\n(job diário)\nou confirmar(empresa)\n[hoje > dataExpiracao]"),
        "    con -> fim_con; can -> fim_can; exp -> fim_exp;",
        "    { rank=same; con; can; exp }",
        nota("n1", "Qualquer evento não previsto no estado atual\n"
                   "(ex.: confirmar em Cancelado, voltar de Confirmado\n"
                   "para Solicitado) lança TransicaoInvalidaException\n"
                   "→ HTTP 422. Estados finais não têm saída."),
        '    n1 -> agu [style=dashed, arrowhead=none, color="#C9B458", constraint=false];',
        "    { rank=same; agu; n1 }",
        "  }", "}",
    ]
    salvar("f1_ciclo_resgate", "estados_resgate", L)


def f1_visao():
    raias = [("alu", "Aluno"), ("emp", "Empresa parceira"), ("ctl", "Controller + TransacaoService"),
             ("res", "ResgateVantagem\n(contexto) + EstadoResgate"), ("job", "ExpiracaoResgateJob"),
             ("not", "NotificacaoService")]
    nos = [
        dict(id="i", raia="alu", linha=0, tipo="inicio"),
        dict(id="a1", raia="alu", linha=1, tipo="ref", texto="SD07 Consultar vantagens"),
        dict(id="a2", raia="alu", linha=2, tipo="acao", texto="Solicitar resgate\nda vantagem"),
        dict(id="c1", raia="ctl", linha=2, tipo="acao", texto="Validar vantagem ativa\ne saldo (lock pessimista)"),
        dict(id="d1", raia="ctl", linha=3, tipo="decisao", texto="válido?"),
        dict(id="a3", raia="alu", linha=3, tipo="erro", texto="Exibir erro\n(HTTP 422)"),
        dict(id="ff1", raia="alu", linha=4, tipo="fluxo_fim"),
        dict(id="r1", raia="res", linha=3, tipo="acao", texto="new ResgateVantagem()\nestado = Solicitado\n(debita o custo)"),
        dict(id="r2", raia="res", linha=4, tipo="acao", texto="estado.emitirCupom(ctx)\n→ Aguardando utilização"),
        dict(id="n1", raia="not", linha=4, tipo="acao", texto="Emails: cupom ao aluno\ne aviso à empresa"),
        dict(id="m0", raia="res", linha=5, tipo="decisao", texto="próximo evento"),
        # ramo empresa
        dict(id="e1", raia="emp", linha=6, tipo="acao", texto="Conferir código\napresentado pelo aluno"),
        dict(id="r3", raia="res", linha=7, tipo="acao", texto="estado.confirmar(ctx, empresa)"),
        dict(id="d2", raia="res", linha=8, tipo="decisao", texto="dentro do prazo?"),
        dict(id="r4", raia="res", linha=9, tipo="ok", texto="→ Confirmado"),
        # ramo cancelamento
        dict(id="a4", raia="alu", linha=6, tipo="acao", texto="Desistir do cupom\n(ou empresa recusa)"),
        dict(id="c2", raia="ctl", linha=7, tipo="acao", texto="cancelarResgate(codigo,\nsolicitante, motivo)"),
        dict(id="r5", raia="res", linha=10, tipo="acao", texto="estado.cancelar(ctx, solicitante)"),
        dict(id="d3", raia="res", linha=11, tipo="decisao", texto="transição\npermitida?"),
        dict(id="r6", raia="res", linha=12, tipo="erro", texto="TransicaoInvalidaException → 422\n(Confirmado, Cancelado, Expirado)"),
        dict(id="r7", raia="res", linha=13, tipo="erro", texto="→ Cancelado\n+ estorno (F3)"),
        # ramo expiração
        dict(id="j1", raia="job", linha=6, tipo="sinal", texto="todo dia 00:10"),
        dict(id="j2", raia="job", linha=7, tipo="acao", texto="Buscar cupons Aguardando\ncom dataExpiracao < hoje"),
        dict(id="r8", raia="res", linha=14, tipo="acao", texto="estado.expirar(ctx)\n→ Expirado"),
        dict(id="n2", raia="not", linha=13, tipo="acao", texto="Emails de\ncancelamento"),
        dict(id="n3", raia="not", linha=14, tipo="acao", texto="Email de expiração\nao aluno"),
        dict(id="m1", raia="ctl", linha=15, tipo="decisao"),
        dict(id="f", raia="ctl", linha=16, tipo="fim"),
    ]
    arestas = [
        ("i", "a1", ""), ("a1", "a2", ""), ("a2", "c1", "POST …/resgates"), ("c1", "d1", ""),
        ("d1", "a3", "[não] "), ("a3", "ff1", ""), ("d1", "r1", " [sim]"), ("r1", "r2", ""),
        ("r2", "n1", "após commit"), ("r2", "m0", ""),
        ("m0", "e1", "[aluno apresenta\ncupom] "), ("e1", "r3", "POST …/conferir"), ("r3", "d2", ""),
        ("d2", "r4", "[sim] "), ("d2", "r8", " [não]"),
        ("m0", "a4", "[desistência] "), ("a4", "c2", ""), ("c2", "r5", ""), ("r5", "d3", ""),
        ("d3", "r6", "[não] "), ("d3", "r7", " [sim]"),
        ("m0", "j1", " [prazo vence]"), ("j1", "j2", ""), ("j2", "r8", "para cada cupom"),
        ("r7", "n2", ""), ("r8", "n3", ""),
        ("r4", "m1", ""), ("r6", "m1", ""), ("n2", "m1", ""), ("n3", "m1", ""), ("m1", "f", ""),
    ]
    salvar("f1_ciclo_resgate", "visao_geral_resgate",
           visao_geral("VisaoResgate", "Visão geral – controle do ciclo de vida do resgate (State)", raias, nos, arestas))


def f1_classes():
    L = cabecalho("ClassesState", "class", "Padrão State aplicado ao ResgateVantagem (integração com a arquitetura)",
                  rankdir="TB", extra=', nodesep=0.45, ranksep=0.7, splines=true')
    L += [
        classe("ctl", "AlunoController / EmpresaParceiraController",
               "", "+ resgatar(...)\n+ confirmar(codigo)\n+ cancelar(codigo, motivo)",
               estereotipo="controller", tipo="alterado"),
        classe("svc", "TransacaoService",
               "", "+ resgatarVantagem(alunoId, vantagemId)\n+ confirmarCupom(empresaId, codigo)\n"
                   "+ cancelarResgate(codigo, solicitante, motivo)", estereotipo="service", tipo="alterado"),
        classe("job", "ExpiracaoResgateJob", "", "@Scheduled(cron = \"0 10 0 * * *\")\n+ expirarVencidos()",
               estereotipo="service"),
        classe("ctx", "ResgateVantagem",
               "- codigoCupom: String\n- status: StatusResgate  {JPA}\n- dataSolicitacao, dataExpiracao\n"
               "- dataConfirmacao, dataCancelamento",
               "+ emitirCupom(prazo: Period)\n+ confirmar(empresa: EmpresaParceira)\n"
               "+ cancelar(s: Usuario, motivo)\n+ expirar(hoje: LocalDate)\n~ mudarPara(novo: StatusResgate)\n"
               "- estado(): EstadoResgate", estereotipo="entity · contexto", tipo="alterado"),
        classe("enum", "StatusResgate",
               "SOLICITADO\nAGUARDANDO_UTILIZACAO\nCONFIRMADO\nCANCELADO\nEXPIRADO",
               "+ comportamento(): EstadoResgate", estereotipo="enumeration", tipo="alterado"),
        classe("st", "EstadoResgate",
               None, "+ emitirCupom(r, prazo)\n+ confirmar(r, empresa)\n+ cancelar(r, s, motivo)\n"
                     "+ expirar(r, hoje)\n# invalida(evento): TransicaoInvalidaException",
               estereotipo="abstract · state", abstrata=True),
        classe("s1", "Solicitado", None, "+ emitirCupom(r, prazo)\n+ cancelar(r, s, motivo)"),
        classe("s2", "AguardandoUtilizacao", None,
               "+ confirmar(r, empresa)\n+ cancelar(r, s, motivo)\n+ expirar(r, hoje)"),
        classe("s3", "Confirmado", None, " (final: herda\n invalida() para tudo)"),
        classe("s4", "Cancelado", None, " (final)"),
        classe("s5", "Expirado", None, " (final)"),
        classe("exc", "TransicaoInvalidaException", None, None, estereotipo="exception"),
        classe("cfg", "ConfiguracaoSistema", "", "+ prazoValidadeCupom(): Period", estereotipo="component · parâmetros (application.properties)"),
        legenda_classes(),
        dependencia("ctl", "svc"),
        associacao("svc", "ctx", "carrega com lock\ne delega o evento"),
        associacao("job", "ctx", "expirar(hoje)"),
        dependencia("svc", "cfg", "prazo"),
        associacao("ctx", "enum", "status"),
        dependencia("enum", "st", "mapeia para\n(instância única)"),
        heranca("s1", "st"), heranca("s2", "st"), heranca("s3", "st"), heranca("s4", "st"), heranca("s5", "st"),
        dependencia("st", "exc", "lança"),
        "    { rank=same; ctl; job; legenda }",
        "    { rank=same; ctx; cfg }",
        "  }", "}",
    ]
    salvar("f1_ciclo_resgate", "classes_state", L)


# =====================================================================================
# F2 – Emissão de cupons e comprovantes de resgate (enunciado 2.4) – padrão Factory Method
# =====================================================================================

def f2_estados():
    L = cabecalho("EstadosDocumento", "stm", "DocumentoResgate – ciclo de vida do cupom / comprovante / voucher",
                  extra=', nodesep=0.8, ranksep=0.7, splines=true')
    L += [
        inicial("ini"),
        "    subgraph cluster_ativo {",
        f'      label=<<B>Válido</B>>; labeljust=l; style="rounded,filled"; fillcolor="#F7F9FC"; color="{AZUL}"; '
        'penwidth=1.3; margin=16;',
        "  " + estado("em", "Em emissão",
                      "entry / emissor.criarDocumento(resgate)\n         (factory method por categoria)\n"
                      "do / gerarCodigo(); identificarResgate();\n      preencherDadosEspecificos()"),
        "  " + estado("disp", "Disponível",
                      "entry / renderizarHtml() e anexar ao email\nentry / exibir na aba \"Cupons\" do aluno"),
        "  " + estado("pend", "Envio pendente",
                      "entry / agendar reenvio (até 3 tentativas)\n(SMTP indisponível ou modo simulado)",
                      cor=LARANJA, fundo=LARANJA_CLARO),
        "  " + escolha("ch"),
        "    }",
        estado("uti", "Utilizado", "entry / carimbar \"UTILIZADO\" e data", cor=VERDE, fundo=VERDE_CLARO),
        estado("inv", "Invalidado", "entry / carimbar \"CANCELADO\"\nentry / remover da carteira do aluno",
               cor=VERMELHO, fundo=VERMELHO_CLARO),
        estado("ven", "Vencido", "entry / carimbar \"EXPIRADO\"", cor=LARANJA, fundo=LARANJA_CLARO),
        final("f1"), final("f2"), final("f3"),
        rotulo_aresta("ini", "em", "resgate entra em\nAguardando utilização (F1)"),
        rotulo_aresta("em", "ch", "documento montado\n/ enviarPorEmail()"),
        rotulo_aresta("ch", "disp", "[email enviado]"),
        rotulo_aresta("ch", "pend", "[falha no envio]"),
        rotulo_aresta("pend", "disp", "reenviar() [tentativas < 3]"),
        rotulo_aresta("disp", "uti", "resgateConfirmado (F1)", 'ltail=cluster_ativo'),
        rotulo_aresta("disp", "inv", "resgateCancelado (F1)", 'ltail=cluster_ativo'),
        rotulo_aresta("disp", "ven", "resgateExpirado (F1)", 'ltail=cluster_ativo'),
        "    uti -> f1; inv -> f2; ven -> f3;",
        "    { rank=same; uti; inv; ven }",
        nota("n1", "O documento acompanha o resgate: as transições de saída\n"
                   "do estado composto Válido valem para qualquer subestado\n"
                   "(inclusive Envio pendente). O aluno sempre pode baixar\n"
                   "o documento na aba Cupons, mesmo sem o email."),
        "  }", "}",
    ]
    salvar("f2_emissao_documentos", "estados_documento", L)


def f2_visao():
    raias = [("alu", "Aluno"), ("svc", "TransacaoService"), ("reg", "RegistroEmissores"),
             ("emi", "EmissorDocumento\n(creator concreto)"), ("doc", "DocumentoResgate\n(produto concreto)"),
             ("not", "NotificacaoService"), ("emp", "Empresa parceira")]
    nos = [
        dict(id="i", raia="alu", linha=0, tipo="inicio"),
        dict(id="a1", raia="alu", linha=1, tipo="ref", texto="SD08 Resgatar vantagem"),
        dict(id="s1", raia="svc", linha=2, tipo="acao", texto="Resgate criado\n(estado Solicitado – F1)"),
        dict(id="s2", raia="svc", linha=3, tipo="acao", texto="emissores.para(\nvantagem.categoria)"),
        dict(id="g1", raia="reg", linha=3, tipo="acao", texto="Localizar emissor\nno mapa por categoria"),
        dict(id="dg", raia="reg", linha=4, tipo="decisao", texto="categoria\nregistrada?"),
        dict(id="g2", raia="reg", linha=5, tipo="erro", texto="CategoriaSemEmissorException"),
        dict(id="s3", raia="svc", linha=6, tipo="erro", texto="falhaNaEmissao → resgate\nCancelado (rollback do débito)"),
        dict(id="a2", raia="alu", linha=7, tipo="erro", texto="Exibir erro\n(HTTP 422)"),
        dict(id="ff", raia="alu", linha=8, tipo="fluxo_fim"),
        dict(id="e1", raia="emi", linha=5, tipo="acao", texto="emitir(resgate)\n(template)"),
        dict(id="e2", raia="emi", linha=6, tipo="acao", texto="criarDocumento(resgate)\n«factory method»"),
        dict(id="dc", raia="doc", linha=6, tipo="decisao", texto="polimorfismo"),
        dict(id="d1", raia="doc", linha=7, tipo="acao", texto="CupomRestaurante\n% ou valor + estabelecimento"),
        dict(id="d2", raia="doc", linha=8, tipo="acao", texto="ComprovanteMensalidade\nvalor + identificação do aluno"),
        dict(id="d3", raia="doc", linha=9, tipo="acao", texto="VoucherProduto\nproduto + local de retirada"),
        dict(id="md", raia="doc", linha=10, tipo="decisao"),
        dict(id="d4", raia="doc", linha=11, tipo="acao", texto="gerarCodigo()\nidentificarResgate()"),
        dict(id="s4", raia="svc", linha=12, tipo="acao", texto="Persistir documento\nresgate → Aguardando utilização"),
        dict(id="n1", raia="not", linha=12, tipo="acao", texto="Montar email com\ndocumento.renderizarHtml()"),
        dict(id="dn", raia="not", linha=13, tipo="decisao", texto="enviou?"),
        dict(id="n2", raia="not", linha=14, tipo="acao", texto="Marcar Envio pendente\ne agendar reenvio"),
        dict(id="a3", raia="alu", linha=15, tipo="ok", texto="Receber / baixar\no documento"),
        dict(id="p1", raia="emp", linha=15, tipo="acao", texto="Receber aviso\ndo resgate"),
        dict(id="p2", raia="emp", linha=16, tipo="ref", texto="F1 Confirmar\nutilização"),
        dict(id="f", raia="emp", linha=17, tipo="fim"),
    ]
    arestas = [
        ("i", "a1", ""), ("a1", "s1", ""), ("s1", "s2", ""), ("s2", "g1", ""), ("g1", "dg", ""),
        ("dg", "g2", "[não] "), ("g2", "s3", ""), ("s3", "a2", ""), ("a2", "ff", ""),
        ("dg", "e1", " [sim]"), ("e1", "e2", ""), ("e2", "dc", ""),
        ("dc", "d1", "[RESTAURANTE] "), ("dc", "d2", "[MENSALIDADE] "), ("dc", "d3", "[PRODUTO] "),
        ("d1", "md", ""), ("d2", "md", ""), ("d3", "md", ""), ("md", "d4", ""),
        ("d4", "s4", "documento"), ("s4", "n1", "após commit"), ("n1", "dn", ""),
        ("dn", "n2", "[não] "), ("dn", "a3", " [sim]"), ("n2", "a3", "reenvio ok\nou aba Cupons"),
        ("n1", "p1", "aviso à empresa"), ("a3", "p2", "apresenta\no código"), ("p1", "p2", ""), ("p2", "f", ""),
    ]
    salvar("f2_emissao_documentos", "visao_geral_emissao",
           visao_geral("VisaoEmissao", "Visão geral – emissão de cupons e comprovantes (Factory Method)",
                       raias, nos, arestas))


def f2_classes():
    L = cabecalho("ClassesFactory", "class", "Padrão Factory Method na emissão de documentos de resgate",
                  extra=', nodesep=0.4, ranksep=0.75, splines=true')
    L += [
        classe("svc", "TransacaoService", "", "+ resgatarVantagem(alunoId, vantagemId)", estereotipo="service",
               tipo="alterado"),
        classe("not", "NotificacaoService", "", "+ enviarDocumento(doc: DocumentoResgate)", estereotipo="service",
               tipo="alterado"),
        classe("reg", "RegistroEmissores",
               "- emissores: Map<CategoriaVantagem, EmissorDocumento>",
               "+ RegistroEmissores(lista: List<EmissorDocumento>)\n+ para(c: CategoriaVantagem): EmissorDocumento",
               estereotipo="component"),
        classe("cre", "EmissorDocumento",
               None, "+ emitir(r: ResgateVantagem): DocumentoResgate\n# criarDocumento(r): DocumentoResgate {abstract}\n"
                     "+ categoria(): CategoriaVantagem {abstract}",
               estereotipo="abstract · creator", abstrata=True),
        classe("c1", "EmissorCupomRestaurante", None, "# criarDocumento(r)\n+ categoria() = RESTAURANTE",
               estereotipo="component"),
        classe("c2", "EmissorComprovanteMensalidade", None, "# criarDocumento(r)\n+ categoria() = MENSALIDADE",
               estereotipo="component"),
        classe("c3", "EmissorVoucherProduto", None, "# criarDocumento(r)\n+ categoria() = PRODUTO",
               estereotipo="component"),
        classe("prd", "DocumentoResgate",
               "- codigo: String\n- dataEmissao: LocalDateTime\n- situacao: SituacaoDocumento",
               "+ gerarCodigo(): String\n+ identificarResgate(): String\n+ renderizarHtml(): String {abstract}\n"
               "+ assuntoEmail(): String {abstract}",
               estereotipo="entity · abstract product", abstrata=True),
        classe("p1", "CupomRestaurante", "- percentualDesconto\n- valorDesconto\n- estabelecimento",
               "+ renderizarHtml()", estereotipo="entity"),
        classe("p2", "ComprovanteMensalidade", "- valorBeneficio\n- matriculaAluno\n- instituicao",
               "+ renderizarHtml()", estereotipo="entity"),
        classe("p3", "VoucherProduto", "- produto\n- localRetirada\n- instrucoesRetirada",
               "+ renderizarHtml()", estereotipo="entity"),
        classe("res", "ResgateVantagem", "", "", estereotipo="entity", tipo="alterado"),
        classe("van", "Vantagem", "- categoria: CategoriaVantagem  «novo»\n- detalhes (%, valor, produto…)", "",
               estereotipo="entity", tipo="alterado"),
        classe("cat", "CategoriaVantagem", "RESTAURANTE\nMENSALIDADE\nPRODUTO", None, estereotipo="enumeration"),
        legenda_classes(),
        dependencia("svc", "reg", "para(categoria)"),
        dependencia("svc", "cre", "emitir(resgate)"),
        dependencia("svc", "not", "após commit"),
        associacao("reg", "cre", "", "1..*", "headport=e"),
        heranca("c1", "cre"), heranca("c2", "cre"), heranca("c3", "cre"),
        dependencia("cre", "prd", "cria"),
        heranca("p1", "prd"), heranca("p2", "prd"), heranca("p3", "prd"),
        dependencia("c1", "p1", "«create»", "constraint=false"),
        dependencia("c2", "p2", "«create»", "constraint=false"),
        dependencia("c3", "p3", "«create»", "constraint=false"),
        composicao("res", "prd", "documento", "1"),
        associacao("res", "van", "vantagem"),
        associacao("van", "cat", "categoria"),
        dependencia("not", "prd", "renderizarHtml()"),
        "    { rank=same; svc; legenda }",
        "    { rank=same; reg; not; res }",
        "  }", "}",
    ]
    salvar("f2_emissao_documentos", "classes_factory_method", L)


# =====================================================================================
# F3 – Histórico e reversão de operações (enunciado 2.6) – padrão Command
# =====================================================================================

def f3_estados():
    L = cabecalho("EstadosOperacao", "stm", "RegistroOperacao – ciclo de vida de uma operação de moedas",
                  extra=', nodesep=0.85, ranksep=0.7, splines=true')
    L += [
        inicial("ini"),
        estado("reg", "Registrada", "entry / gravar tipo, parâmetros, solicitante\n         e dataSolicitacao"),
        escolha("ch"),
        estado("pen", "Pendente", "do / aguardar dataAgendada\n(envio de moedas agendado)"),
        estado("exe", "Em execução", "do / comando.executar()\n      (transação + lock das contas)"),
        estado("efe", "Efetivada", "entry / vincular Transacao gerada\nentry / registrar dataExecucao",
               cor=VERDE, fundo=VERDE_CLARO),
        estado("fal", "Falhou", "entry / registrar motivo da falha\n(ex.: saldo insuficiente na data)",
               cor=VERMELHO, fundo=VERMELHO_CLARO),
        estado("can", "Cancelada", "entry / registrar quem cancelou\n(nada foi movimentado)",
               cor=VERMELHO, fundo=VERMELHO_CLARO),
        estado("est", "Estornada",
               "entry / vincular a operação compensatória\n         (tipo ESTORNO, operacaoOriginal = esta)\n"
               "a transação original é preservada", cor=LARANJA, fundo=LARANJA_CLARO),
        final("f1"), final("f2"), final("f3"), final("f4"),
        rotulo_aresta("ini", "reg", "submeter(comando, solicitante)"),
        rotulo_aresta("reg", "ch", ""),
        rotulo_aresta("ch", "pen", "[agendada para\ndata futura]"),
        rotulo_aresta("ch", "exe", "[imediata]"),
        rotulo_aresta("pen", "exe", "when(agora ≥ dataAgendada)\n(job do agendador)"),
        rotulo_aresta("pen", "can", "cancelar(solicitante)\n[solicitante ∨ admin]"),
        rotulo_aresta("exe", "efe", "[regras atendidas]"),
        rotulo_aresta("exe", "fal", "[regra de negócio violada]\n/ rollback"),
        rotulo_aresta("efe", "est", "estornar(admin, motivo)\n[comando.podeEstornar()]\n/ executar comando compensatório"),
        "    est -> f1; fal -> f2; can -> f3;",
        rotulo_aresta("efe", "f4", "[não estornável:\nESTORNO, resgate Confirmado]"),
        "    { rank=same; fal; est; can }",
        nota("n1", "Estorno nunca apaga a transação original:\n"
                   "gera uma nova operação ESTORNO (também\n"
                   "Registrada → Em execução → Efetivada) que\n"
                   "aponta para a original. Um ESTORNO não pode\n"
                   "ser estornado."),
        '    n1 -> est [style=dashed, arrowhead=none, color="#C9B458", constraint=false];',
        "  }", "}",
    ]
    salvar("f3_historico_operacoes", "estados_operacao", L)


def f3_visao():
    raias = [("sol", "Solicitante\n(professor / aluno)"), ("ctl", "Controller\n(client do Command)"),
             ("inv", "GerenciadorOperacoes\n(invoker)"), ("cmd", "OperacaoMoeda\n(comando concreto)"),
             ("rec", "Receptores\n(Professor, Aluno, Resgate)"), ("his", "HistoricoOperacoes\n(RegistroOperacao)"),
             ("adm", "Administrador")]
    nos = [
        dict(id="i", raia="sol", linha=0, tipo="inicio"),
        dict(id="s1", raia="sol", linha=1, tipo="acao", texto="Solicitar operação\n(enviar moedas, resgatar;\nagora ou agendada)"),
        dict(id="c1", raia="ctl", linha=2, tipo="acao", texto="Criar comando concreto\nEnviarMoedasCommand /\nResgatarVantagemCommand"),
        dict(id="v1", raia="inv", linha=3, tipo="acao", texto="submeter(cmd, solicitante)"),
        dict(id="h1", raia="his", linha=3, tipo="acao", texto="Gravar Registrada\n(tipo, parâmetros JSON)"),
        dict(id="dv", raia="inv", linha=4, tipo="decisao", texto="agendada?"),
        dict(id="h2", raia="his", linha=5, tipo="acao", texto="Pendente"),
        dict(id="ds", raia="sol", linha=6, tipo="decisao", texto="desiste antes\nda data?"),
        dict(id="v2", raia="inv", linha=7, tipo="acao", texto="cancelar(id, solicitante)"),
        dict(id="h3", raia="his", linha=8, tipo="erro", texto="Cancelada"),
        dict(id="ff1", raia="his", linha=9, tipo="fluxo_fim"),
        dict(id="sg", raia="inv", linha=8, tipo="sinal", texto="data chegou (job)"),
        dict(id="mv", raia="inv", linha=9, tipo="decisao"),
        dict(id="k1", raia="cmd", linha=9, tipo="acao", texto="executar():\nvalidar regras"),
        dict(id="r1", raia="rec", linha=10, tipo="acao", texto="Debitar / creditar saldos\n(lock pessimista)"),
        dict(id="dk", raia="cmd", linha=11, tipo="decisao", texto="sucesso?"),
        dict(id="h4", raia="his", linha=12, tipo="erro", texto="Falhou + motivo"),
        dict(id="s2", raia="sol", linha=13, tipo="erro", texto="Exibir erro (422)"),
        dict(id="ff2", raia="sol", linha=14, tipo="fluxo_fim"),
        dict(id="h5", raia="his", linha=13, tipo="ok", texto="Efetivada\n+ Transacao vinculada"),
        dict(id="s3", raia="sol", linha=14, tipo="ok", texto="Ver no histórico\n/ extrato"),
        dict(id="da", raia="adm", linha=15, tipo="decisao", texto="pedido de\nestorno?"),
        dict(id="a1", raia="adm", linha=16, tipo="acao", texto="Consultar histórico e\nsolicitar estorno com motivo"),
        dict(id="v3", raia="inv", linha=17, tipo="acao", texto="estornar(id, admin, motivo)"),
        dict(id="k2", raia="cmd", linha=18, tipo="decisao", texto="podeEstornar()?"),
        dict(id="a2", raia="adm", linha=19, tipo="erro", texto="Estorno recusado (422)\nex.: aluno já gastou as\nmoedas, resgate Confirmado"),
        dict(id="k3", raia="cmd", linha=19, tipo="acao", texto="gerarEstorno():\nEstornoCommand\n(compensatório)"),
        dict(id="r2", raia="rec", linha=20, tipo="acao", texto="Movimentação inversa\n(resgate: estado.cancelar – F1)"),
        dict(id="h6", raia="his", linha=21, tipo="ok", texto="ESTORNO Efetivada →\noriginal; original = Estornada"),
        dict(id="m", raia="adm", linha=22, tipo="decisao"),
        dict(id="f", raia="adm", linha=23, tipo="fim"),
    ]
    arestas = [
        ("i", "s1", ""), ("s1", "c1", "requisição REST"), ("c1", "v1", ""), ("v1", "h1", ""), ("v1", "dv", ""),
        ("dv", "h2", " [sim]"), ("h2", "ds", ""), ("ds", "v2", " [sim]"), ("v2", "h3", ""), ("h3", "ff1", ""),
        ("ds", "sg", "[não] "), ("sg", "mv", ""), ("dv", "mv", "[não] "), ("mv", "k1", ""),
        ("k1", "r1", ""), ("r1", "dk", ""), ("dk", "h4", "[não] / rollback"), ("h4", "s2", ""), ("s2", "ff2", ""),
        ("dk", "h5", " [sim]"), ("h5", "s3", ""), ("h5", "da", ""),
        ("da", "a1", "[sim] "), ("da", "m", " [não]"), ("a1", "v3", ""), ("v3", "k2", ""),
        ("k2", "a2", "[não] "), ("k2", "k3", " [sim]"), ("k3", "r2", ""), ("r2", "h6", ""),
        ("a2", "m", ""), ("h6", "m", ""), ("m", "f", ""),
    ]
    salvar("f3_historico_operacoes", "visao_geral_operacoes",
           visao_geral("VisaoOperacoes", "Visão geral – histórico e reversão de operações (Command)",
                       raias, nos, arestas))


def f3_classes():
    L = cabecalho("ClassesCommand", "class", "Padrão Command no histórico e reversão de operações",
                  extra=', nodesep=0.4, ranksep=0.75, splines=true')
    L += [
        classe("ctl", "ProfessorController / AlunoController\n/ OperacaoController (admin)", "",
               "+ enviar(req) / resgatar(req)\n+ cancelar(id)\n+ estornar(id, motivo)\n+ historico(filtros)",
               estereotipo="controller · client", tipo="alterado"),
        classe("inv", "GerenciadorOperacoes",
               "", "+ submeter(c: OperacaoMoeda, s: Usuario): RegistroOperacao\n+ cancelar(id, s: Usuario)\n"
                   "+ estornar(id, admin, motivo): RegistroOperacao\n+ executarAgendadas()  @Scheduled",
               estereotipo="service · invoker"),
        classe("cmd", "OperacaoMoeda",
               None, "+ executar(): Transacao\n+ podeCancelar(): boolean\n+ podeEstornar(): boolean\n"
                     "+ gerarEstorno(motivo): OperacaoMoeda\n+ tipo(): TipoOperacao\n+ parametros(): Map",
               estereotipo="interface · command"),
        classe("k1", "EnviarMoedasCommand", "- professorId, alunoId\n- valor, motivo", "+ executar()\n+ gerarEstorno(m)"),
        classe("k2", "ResgatarVantagemCommand", "- alunoId, vantagemId", "+ executar()\n+ gerarEstorno(m)"),
        classe("k3", "EstornoCommand", "- original: RegistroOperacao\n- motivo",
               "+ executar()\n+ podeEstornar() = false"),
        classe("his", "RegistroOperacao",
               "- tipo: TipoOperacao\n- status: StatusOperacao\n- solicitante: Usuario\n- parametros: String (JSON)\n"
               "- dataSolicitacao, dataAgendada, dataExecucao\n- transacao: Transacao\n- operacaoOriginal: RegistroOperacao\n"
               "- motivo: String", "+ marcarEfetivada(t)\n+ marcarEstornada(estorno)",
               estereotipo="entity"),
        classe("rep", "RegistroOperacaoRepository", "", "+ findPendentesAte(agora)\n+ historico(filtros)",
               estereotipo="repository"),
        classe("fab", "FabricaComandos", "", "+ reconstruir(r: RegistroOperacao): OperacaoMoeda",
               estereotipo="component"),
        classe("prof", "Professor", "", "+ debitarMoedas(v)\n+ receberEstorno(v)  «novo»", estereotipo="entity · receiver",
               tipo="alterado"),
        classe("alu", "Aluno", "", "+ receberMoedas(v)\n+ debitarMoedas(v)", estereotipo="entity · receiver",
               tipo="existente"),
        classe("res", "ResgateVantagem", "", "+ cancelar(s, motivo)  (State – F1)",
               estereotipo="entity · receiver", tipo="alterado"),
        classe("tra", "Transacao", "", "", estereotipo="entity (abstract)", tipo="existente"),
        classe("est", "EstornoMoeda", "- original: Transacao\n- motivo", "", estereotipo="entity"),
        legenda_classes(),
        dependencia("ctl", "inv"),
        dependencia("ctl", "cmd", "cria"),
        associacao("inv", "cmd", "executa"),
        associacao("inv", "rep", "registra"),
        dependencia("inv", "fab", "agendadas"),
        dependencia("fab", "cmd", "cria"),
        associacao("rep", "his", "", "*"),
        realizacao("k1", "cmd"), realizacao("k2", "cmd"), realizacao("k3", "cmd"),
        dependencia("k1", "prof"), dependencia("k1", "alu"), dependencia("k2", "alu"), dependencia("k2", "res"),
        dependencia("k3", "alu", "movimentação\ninversa"),
        dependencia("k1", "k3", "«create»", "constraint=false"),
        associacao("his", "tra", "transacao", "0..1"),
        associacao("his", "his", "operacaoOriginal", "0..1"),
        heranca("est", "tra"),
        dependencia("k3", "est", "«create»"),
        "    { rank=same; ctl; legenda }",
        "  }", "}",
    ]
    salvar("f3_historico_operacoes", "classes_command", L)


if __name__ == "__main__":
    for f in (f1_estados, f1_visao, f1_classes, f2_estados, f2_visao, f2_classes, f3_estados, f3_visao, f3_classes):
        f()
    for g in gerados:
        print(g)
