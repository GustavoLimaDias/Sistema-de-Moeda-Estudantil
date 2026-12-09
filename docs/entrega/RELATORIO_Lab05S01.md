# Lab05S01 · Sistema de Moeda Estudantil (Release 3)

**PUC Minas · Engenharia de Software · Laboratório de Desenvolvimento de Software · 2º semestre/2026**<br>
Profa. Milena Menezes Adão · Integrante: **Gustavo Lima Dias**<br>
Repositório: <https://github.com/GustavoLimaDias/Sistema-de-Moeda-Estudantil/tree/release-3>

A Release 3 evolui o sistema com funcionalidades avançadas apoiadas em padrões de projeto. Esta sprint
(Lab05S01) entrega a **seleção das funcionalidades, os problemas de projeto, os padrões GRASP e GoF
justificados, a integração com a arquitetura existente, um diagrama de estados e um diagrama de visão geral
para cada funcionalidade**. O enunciado pede duas funcionalidades nesta sprint e três na Release; por isso as três
escolhidas já estão modeladas aqui, e o código entra nas próximas sprints.

## 1. Funcionalidades escolhidas

| # | Funcionalidade (enunciado) | Problema de projeto | Padrão GoF | Principais padrões GRASP | Objeto do diagrama de estados |
|---|---|---|---|---|---|
| F1 | 2.3 Controle do ciclo de vida dos resgates | Regras de transição espalhadas em `if`/`switch` sobre um enum | **State** | Polimorfismo, Especialista na Informação, Variações Protegidas, Controlador | `ResgateVantagem` |
| F2 | 2.4 Emissão de cupons e comprovantes | Criar o documento certo para cada categoria sem uma classe que decida tudo com condicionais | **Factory Method** | Criador, Invenção Pura, Polimorfismo, Variações Protegidas, Indireção | `DocumentoResgate` |
| F3 | 2.6 Histórico e reversão de operações | Representar envio e resgate como objetos registráveis, canceláveis e estornáveis, independentes de quem os solicita | **Command** | Controlador, Indireção, Invenção Pura, Especialista na Informação, Criador | `RegistroOperacao` |

**Por que estas três.** Elas atacam os pontos frágeis reais da Release 2 e se encaixam umas nas outras:

* Hoje `ResgateVantagem` guarda um enum `StatusResgate {PENDENTE, CONFERIDO, CANCELADO}`, e `conferir()` e
  `cancelar()` repetem o mesmo teste `if (status != PENDENTE)`. Não existe prazo de validade nem expiração. **F1**
  organiza esse ciclo de vida.
* O cupom é só um código de 12 caracteres, igual para qualquer vantagem. **F2** cria cupom, comprovante ou voucher
  conforme a categoria da vantagem.
* O estorno da Release 2 não é uma operação própria: o extrato *deduz* uma linha "ESTORNO" a partir do status
  `CANCELADO`. **F3** registra cada operação e cria estornos como operações compensatórias, preservando o histórico.

Ligações entre elas: a entrada em *Aguardando utilização* (F1) dispara a emissão do documento (F2); as saídas para
*Confirmado*, *Cancelado* e *Expirado* (F1) mudam a situação do documento (F2); o cancelamento de um resgate devolve
as moedas por uma operação compensatória registrada no histórico (F3), e o estorno administrativo de um resgate passa
pela máquina de estados (F1).

## 2. Arquitetura existente (ponto de partida)

| Camada | Pacote | Elementos atuais |
|---|---|---|
| View | `static/` | HTML + JS consumindo a API REST com token Bearer |
| Controller | `controller/` | `AlunoController`, `ProfessorController`, `EmpresaParceiraController`, `AdminController` |
| Model (regras) | `service/` | `TransacaoService`, `NotificacaoService` (eventos após o commit), `CreditoSemestralService` (`@Scheduled`) |
| Model (domínio) | `model/` | `Usuario` ◄ `Aluno`, `Professor`, `EmpresaParceira`, `Administrador`; `Transacao` ◄ `TransferenciaMoeda`, `ResgateVantagem`, `CreditoSemestral` (JPA, herança JOINED) |
| Persistência | `repository/` | Spring Data JPA, bloqueio pessimista em saldos e cupons |
| Banco | — | H2 (desenvolvimento) / PostgreSQL (Render, perfil `prod`) |

Os padrões entram **dentro da camada Model**, sem mudar a fronteira MVC. Os controllers continuam magros: recebem a
requisição, identificam o usuário logado (`@UsuarioLogado`) e delegam. As transações (`@Transactional`) e os
eventos de email após o commit da Release 2 são mantidos.

Nos diagramas de classes, a cor indica o impacto: **azul** = classe nova, **laranja** = classe existente alterada,
**cinza** = classe existente sem alteração.

---

## 3. F1 · Controle do ciclo de vida dos resgates (padrão State)

### 3.1 Problema identificado

Um resgate passa por *Solicitado → Aguardando utilização → Confirmado / Cancelado / Expirado*, e cada evento
(confirmar, cancelar, expirar) só é válido em certos estados. Um resgate confirmado, por exemplo, não pode voltar a
*Solicitado* nem ser cancelado. Com um enum e condicionais, cada novo estado ou regra obriga a mexer em todos os métodos
que testam o status (`conferir`, `cancelar`, futura `expirar`, extrato, emails). O resultado são estruturas
condicionais extensas e regras duplicadas, que é justamente o desafio do enunciado.

### 3.2 Responsabilidades e atribuição

| Responsabilidade | Classe | Padrão GRASP |
|---|---|---|
| Receber os eventos do usuário (resgatar, confirmar, cancelar) | `AlunoController`, `EmpresaParceiraController` | Controlador |
| Orquestrar a operação: transação, lock, saldo, eventos de email | `TransacaoService` | Controlador (de caso de uso), Coesão Alta |
| Conhecer o estado atual, as datas e o prazo do cupom | `ResgateVantagem` (contexto) | Especialista na Informação |
| Decidir se um evento é permitido e qual é o próximo estado | `Solicitado`, `AguardandoUtilizacao`, `Confirmado`, `Cancelado`, `Expirado` | Polimorfismo, Variações Protegidas |
| Recusar eventos inválidos de forma uniforme | `EstadoResgate.invalida()` → `TransicaoInvalidaException` (HTTP 422) | Polimorfismo |
| Disparar a expiração por tempo | `ExpiracaoResgateJob` (`@Scheduled`, diário) | Invenção Pura, Controlador |
| Fornecer o prazo de validade do cupom | `ConfiguracaoSistema` (parâmetros em `application.properties`) | Invenção Pura, Variações Protegidas |

### 3.3 Justificativa dos padrões

* **Polimorfismo (GRASP)** é o centro da solução: o comportamento que hoje varia com `if (status == …)` passa para
  classes de estado que respondem ao mesmo conjunto de eventos. O GoF **State** é a forma concreta desse polimorfismo:
  o objeto `ResgateVantagem` (contexto) delega `confirmar`, `cancelar`, `expirar` e `emitirCupom` ao seu
  `EstadoResgate`, e cada estado sabe para onde pode ir.
* **Especialista na Informação**: `ResgateVantagem` tem o status, as datas e o vínculo com aluno e vantagem, então é
  ele que expõe os eventos. O serviço não manipula o status diretamente.
* **Variações Protegidas**: o ponto de variação, que são as regras de transição, fica atrás da interface
  `EstadoResgate`. Um novo estado (ex.: *Em disputa*) é uma nova classe; serviço, controllers e repositório não mudam.
* **Baixo Acoplamento e Coesão Alta**: `TransacaoService` deixa de conhecer regras de transição. Ele só carrega o
  resgate com lock, delega o evento e publica o evento de email.
* **Persistência compatível com JPA.** O status continua salvo como `@Enumerated(STRING)`. Cada constante de
  `StatusResgate` aponta para a instância única (sem estado próprio) do seu `EstadoResgate`, e
  `ResgateVantagem.estado()` resolve o objeto a partir do enum. Assim o banco guarda um texto simples e o comportamento
  fica nas classes de estado.

**Alternativas descartadas.** Manter o `switch` no serviço (é o problema descrito no enunciado). Usar uma tabela de
transições `Map<(estado, evento), estado>`: ela resolve o destino, mas não as ações de cada transição (estornar, datar,
notificar), que voltariam a ser condicionais. Adotar Spring State Machine: seria uma dependência pesada para 5 estados
e esconderia o padrão que a disciplina pede para demonstrar.

### 3.4 Integração com a arquitetura existente

* `StatusResgate` passa a `SOLICITADO, AGUARDANDO_UTILIZACAO, CONFIRMADO, CANCELADO, EXPIRADO`. Na migração, `PENDENTE`
  vira `AGUARDANDO_UTILIZACAO` e `CONFERIDO` vira `CONFIRMADO` (script SQL de atualização no perfil `prod`).
* `resgate_vantagem` ganha `data_expiracao`, `data_confirmacao` e `motivo_cancelamento`. A coluna `data_cancelamento`
  já existe.
* `ResgateVantagem.conferir()` e `cancelar()` passam a delegar ao estado; `TransacaoService.conferirCupom` passa a se
  chamar `confirmarCupom`, e os dois métodos de cancelamento (aluno e empresa) viram `cancelarResgate(codigo,
  solicitante, motivo)`.
* Novo `ExpiracaoResgateJob`, no mesmo estilo de `CreditoSemestralService` (cron configurável e execução na inicialização).
* Endpoints mantidos (`/resgates/{codigo}/conferir` e `/cancelar`) e novo `POST /api/admin/resgates/{codigo}/cancelar`.
  O front mostra os 5 estados com cores distintas e a data de validade do cupom.
* `NotificacaoService` ganha o evento `ResgateExpiradoEvent`, publicado e tratado como os eventos atuais (após o commit).

### 3.5 Diagrama de estados – `ResgateVantagem`

![Diagrama de estados do resgate](../uml/release3/f1_ciclo_resgate/estados_resgate.png)

| Origem | Evento [guarda] | Destino | Ações |
|---|---|---|---|
| ● | `resgatar(aluno, vantagem)` [vantagem ativa ∧ saldo ≥ custo] | Solicitado | debitar o custo; registrar `dataSolicitacao` |
| Solicitado | `emitirCupom()` [documento emitido] | Aguardando utilização | gerar código e documento (F2); `dataExpiracao = hoje + prazo`; emails |
| Solicitado | `falhaNaEmissao` | Cancelado | estornar (F3) |
| Aguardando utilização | `confirmar(empresa)` [empresa dona ∧ hoje ≤ validade] | Confirmado | registrar `dataConfirmacao`; notificar aluno |
| Aguardando utilização | `cancelar(solicitante, motivo)` [aluno dono ∨ empresa dona ∨ admin] | Cancelado | operação compensatória de estorno (F3); emails |
| Aguardando utilização | `when(hoje > dataExpiracao)` ou `confirmar` [vencido] | Expirado | email de expiração (sem devolução de moedas) |
| Confirmado, Cancelado, Expirado | qualquer evento | (inalterado) | `TransicaoInvalidaException` → HTTP 422 |

### 3.6 Diagrama de visão geral – fluxo do ciclo de vida

![Visão geral do ciclo de vida do resgate](../uml/release3/f1_ciclo_resgate/visao_geral_resgate.png)

O fluxo começa na consulta de vantagens (ref. SD07 da Release 2). O serviço valida a vantagem e o saldo; no fluxo
alternativo de falha, o aluno recebe o erro 422 e nada é gravado. No fluxo principal o resgate nasce *Solicitado*,
emite o cupom e passa para *Aguardando utilização*, e os emails saem após o commit. Depois o resgate segue um de três
caminhos, cada um numa raia diferente: a **empresa** confere o código (confirma, ou expira se o prazo passou), o
**aluno ou a empresa** desistem (cancelamento com estorno, ou erro 422 se o estado não permitir), ou o **job diário**
expira os cupons vencidos. Em todos os caminhos é o objeto de estado atual que decide a transição.

### 3.7 Diagrama de classes do padrão

![Classes do padrão State](../uml/release3/f1_ciclo_resgate/classes_state.png)

---

## 4. F2 · Emissão de cupons e comprovantes de resgate (padrão Factory Method)

### 4.1 Problema identificado

Cada categoria de vantagem pede um documento diferente: **cupom de restaurante** (código, percentual ou valor do
desconto, estabelecimento), **comprovante de mensalidade** (código, valor do benefício, identificação do aluno) e
**voucher de produto** (código, produto, local e instruções de retirada). Todos compartilham operações comuns: gerar o
código, identificar o resgate e ficar disponível para envio por email. Se `TransacaoService` decidisse com um
`switch (categoria)` qual classe instanciar, toda nova categoria exigiria alterar o serviço, e a lógica de
instanciação ficaria concentrada numa classe só, como o enunciado pede para evitar.

### 4.2 Responsabilidades e atribuição

| Responsabilidade | Classe | Padrão GRASP |
|---|---|---|
| Classificar a vantagem | `Vantagem.categoria: CategoriaVantagem` | Especialista na Informação |
| Encontrar o emissor da categoria sem condicionais | `RegistroEmissores` (`Map<Categoria, Emissor>` montado pelo Spring a partir de `List<EmissorDocumento>`) | Invenção Pura, Indireção |
| Definir o algoritmo comum de emissão (template) | `EmissorDocumento.emitir()` | Coesão Alta |
| Criar o documento concreto | `EmissorCupomRestaurante`, `EmissorComprovanteMensalidade`, `EmissorVoucherProduto` | Criador, Polimorfismo |
| Gerar código e identificar o resgate (comum a todos) | `DocumentoResgate` | Especialista na Informação |
| Montar o conteúdo específico (HTML do email e da aba Cupons) | `CupomRestaurante`, `ComprovanteMensalidade`, `VoucherProduto` | Polimorfismo, Especialista |
| Enviar o documento por email | `NotificacaoService.enviarDocumento(doc)` | Baixo Acoplamento |

### 4.3 Justificativa dos padrões

* **Factory Method (GoF)**: `EmissorDocumento` (*creator*) define `emitir(resgate)`, que chama o método fábrica
  abstrato `criarDocumento(resgate)` e depois executa os passos comuns (`gerarCodigo`, `identificarResgate`,
  `preencherDadosEspecificos`). Cada *creator* concreto instancia o seu *produto* concreto. O código que usa os
  documentos (`TransacaoService`, `NotificacaoService`) conhece só as abstrações `EmissorDocumento` e
  `DocumentoResgate`.
* **Criador (GRASP)**: quem cria o documento é o emissor da categoria, que tem os dados de inicialização (o resgate, a
  vantagem e a empresa) e o conhecimento de como montar aquele tipo. O serviço não faz `new CupomRestaurante(...)`.
* **Invenção Pura e Indireção**: `RegistroEmissores` e os emissores não são conceitos do domínio; existem para tirar
  a responsabilidade de criação do serviço e da entidade. A escolha do emissor é uma consulta ao mapa
  (`emissores.para(categoria)`), não um `if`.
* **Polimorfismo e Variações Protegidas**: uma nova categoria (ex.: *EVENTO* → ingresso) significa uma nova classe de
  documento, um novo emissor anotado com `@Component` e uma constante no enum. O Spring registra o emissor
  automaticamente e nada do que já existe é alterado (aberto/fechado).
* **Coesão Alta**: o conteúdo de cada documento fica na sua classe (`renderizarHtml()`), e `NotificacaoService` só
  embala o HTML no email.

**Alternativas descartadas.** Uma *Simple Factory* com `switch` resolveria a duplicação, mas concentraria toda a
instanciação numa classe que muda a cada categoria. Um *Abstract Factory* seria exagero: não há famílias de objetos
relacionados por categoria, só um produto. Um *Builder* ajuda a montar objetos complexos, mas não escolhe o tipo
concreto.

### 4.4 Integração com a arquitetura existente

* `Vantagem` ganha `categoria` (obrigatória no cadastro de vantagens da empresa) e campos de detalhe por categoria
  (percentual/valor do desconto, produto, local de retirada). As vantagens de exemplo do `DataInitializer` recebem
  categorias (Almoço → RESTAURANTE, Kit de materiais → PRODUTO), e entra uma de mensalidade.
* Nova entidade `DocumentoResgate` (herança JOINED, como `Usuario` e `Transacao`) com as subclasses; relação 1–1 com
  `ResgateVantagem`. O `codigoCupom` atual continua sendo o código do documento, então a conferência pela empresa não
  muda.
* `TransacaoService.resgatarVantagem` passa a chamar `registroEmissores.para(categoria).emitir(resgate)`. Se não houver
  emissor, o resgate vai para *Cancelado* pela transição `falhaNaEmissao` (F1), com rollback do débito.
* `NotificacaoService` envia o HTML de `documento.renderizarHtml()` e controla a situação *Envio pendente* (reenvio
  agendado, até 3 tentativas). O modo simulado da Release 2 continua valendo.
* Novo endpoint `GET /api/alunos/me/resgates/{codigo}/documento` para a aba **Cupons** do aluno mostrar e imprimir o
  documento.

### 4.5 Diagrama de estados – `DocumentoResgate`

![Diagrama de estados do documento de resgate](../uml/release3/f2_emissao_documentos/estados_documento.png)

| Origem | Evento [guarda] | Destino | Ações |
|---|---|---|---|
| ● | resgate entra em *Aguardando utilização* (F1) | Em emissão | `criarDocumento` (factory method), `gerarCodigo`, `identificarResgate`, dados específicos |
| Em emissão | documento montado / `enviarPorEmail()` | (escolha) | — |
| (escolha) | [email enviado] | Disponível | renderizar o HTML; exibir na aba Cupons |
| (escolha) | [falha no envio] | Envio pendente | agendar reenvio |
| Envio pendente | `reenviar()` [tentativas < 3] | Disponível | — |
| Válido (qualquer subestado) | `resgateConfirmado` / `resgateCancelado` / `resgateExpirado` (F1) | Utilizado / Invalidado / Vencido | carimbar a situação no documento |

*Válido* é um estado composto: as três transições de saída valem para qualquer subestado, inclusive *Envio pendente*.

### 4.6 Diagrama de visão geral – fluxo da emissão

![Visão geral da emissão de documentos](../uml/release3/f2_emissao_documentos/visao_geral_emissao.png)

Depois do resgate (ref. SD08), o `TransacaoService` pede ao `RegistroEmissores` o emissor da categoria da vantagem. No
fluxo alternativo em que a categoria não tem emissor, o resgate é cancelado com rollback do débito e o aluno recebe
o erro 422. No fluxo principal, `emitir()` chama o método fábrica `criarDocumento()`. A decisão entre cupom,
comprovante e voucher aparece no diagrama como um losango de **polimorfismo**: quem decide é a subclasse do emissor,
não um `if`. Os passos comuns geram o código, o serviço persiste o documento e o resgate vai para *Aguardando
utilização*. Após o commit, a notificação monta o email com o HTML do documento. Se o envio falhar, o documento fica
em *Envio pendente* e é reenviado, e o aluno também pode baixá-lo na aba Cupons. A empresa recebe o aviso e depois
confirma a utilização (ref. F1).

### 4.7 Diagrama de classes do padrão

![Classes do padrão Factory Method](../uml/release3/f2_emissao_documentos/classes_factory_method.png)

---

## 5. F3 · Histórico e reversão de operações (padrão Command)

### 5.1 Problema identificado

Envio de moedas e resgate de vantagem são hoje métodos de `TransacaoService` chamados direto pelos controllers. Não há
um registro da *operação* separado do efeito financeiro: não dá para consultar o que foi solicitado e por quem,
agendar uma operação, cancelar uma que ainda não foi efetivada, nem estornar de forma auditável. O estorno atual só
existe como interpretação do status do resgate. O enunciado pede operações **encapsuladas e independentes de quem as
solicita ou executa**, com um estorno que **gere uma operação compensatória** e preserve a original.

### 5.2 Responsabilidades e atribuição

| Responsabilidade | Classe | Padrão GRASP |
|---|---|---|
| Traduzir a requisição em uma operação (comando) | `ProfessorController`, `AlunoController`, `OperacaoController` (admin) | Controlador, Criador |
| Receber, registrar, executar, agendar, cancelar e estornar operações | `GerenciadorOperacoes` (*invoker*) | Controlador, Indireção |
| Saber executar a operação e validar as próprias regras | `EnviarMoedasCommand`, `ResgatarVantagemCommand` | Especialista na Informação, Polimorfismo |
| Saber se pode ser cancelada ou estornada e criar a própria compensação | cada comando (`podeEstornar()`, `gerarEstorno()`) | Especialista na Informação, Criador |
| Executar a movimentação inversa ligada à original | `EstornoCommand` → `EstornoMoeda` (nova subclasse de `Transacao`) | Polimorfismo |
| Guardar o histórico (tipo, parâmetros, solicitante, datas, status, vínculos) | `RegistroOperacao` + `RegistroOperacaoRepository` | Invenção Pura |
| Recriar o comando de uma operação agendada a partir do registro | `FabricaComandos` | Invenção Pura, Criador |
| Movimentar saldos | `Professor`, `Aluno`, `ResgateVantagem` (*receivers*) | Especialista na Informação |

### 5.3 Justificativa dos padrões

* **Command (GoF)**: cada operação de negócio vira um objeto (`OperacaoMoeda`) com `executar()`, `podeCancelar()`,
  `podeEstornar()` e `gerarEstorno()`. Os controllers (*clients*) criam o comando; o `GerenciadorOperacoes`
  (*invoker*) executa, registra e administra sem saber o que cada comando faz; os *receivers* são as entidades que já
  existem. É o que permite **registrar, enfileirar (agendar), cancelar e desfazer por compensação** operações
  independentes de quem as solicita.
* **Controlador (GRASP)**: `GerenciadorOperacoes` é o controlador do caso de uso "administrar operações" e o único
  ponto de entrada para executar, cancelar e estornar. Isso garante que nada é executado sem ficar no histórico.
* **Indireção e Baixo Acoplamento**: entre quem pede (professor, aluno, admin, agendador) e quem executa há o
  *invoker* e a interface do comando. O agendador executa uma operação de professor sem conhecer `Professor`.
* **Especialista na Informação e Criador**: o comando tem os parâmetros da operação original, então é ele que sabe
  montar o seu `EstornoCommand` (por exemplo, quem devolve para quem e quanto).
* **Invenção Pura**: `RegistroOperacao` e `FabricaComandos` não são conceitos do domínio, mas mantêm alta a coesão das
  entidades e permitem reconstruir um comando agendado a partir dos parâmetros guardados em JSON.
* **Variações Protegidas**: uma nova operação (ex.: *transferência entre alunos*) é um novo comando, e histórico,
  cancelamento e estorno funcionam sem alteração.

**Regras de estorno (`podeEstornar`)**: envio de moedas é estornável se o aluno ainda tem saldo para devolver o valor;
resgate é estornável só enquanto está em *Aguardando utilização* (o estorno chama `estado.cancelar`, do F1); um
`ESTORNO` nunca é estornado; resgate confirmado não é estornado. Estornos são feitos pelo administrador e exigem
motivo.

**Alternativas descartadas.** O *Memento* restauraria o estado anterior, mas apagaria a história financeira, contrário
ao enunciado. Usar só a tabela `Transacao` como log não representa operações pendentes, canceladas ou que falharam.
*Event sourcing* completo seria um salto de arquitetura desproporcional para o sistema.

### 5.4 Integração com a arquitetura existente

* `TransacaoService.enviarMoedas` e `resgatarVantagem` passam a ser chamados de dentro de
  `EnviarMoedasCommand.executar()` e `ResgatarVantagemCommand.executar()`. As regras e o bloqueio pessimista atuais são
  reaproveitados, e os controllers passam a chamar `gerenciador.submeter(comando, usuarioLogado)`.
* Novas tabelas: `registro_operacao` (com FKs para `transacao` e para a própria operação original) e `estorno_moeda`
  (subclasse JOINED de `transacao`). O extrato passa a mostrar estornos reais vinculados à operação original, no lugar
  da linha deduzida do status.
* Envio agendado: o professor pode programar um envio para uma data futura, que fica *Pendente* e é cancelável até
  ser executado por `GerenciadorOperacoes.executarAgendadas()` (`@Scheduled`). Se a regra falhar na data (ex.: saldo
  insuficiente), a operação fica em *Falhou* com o motivo.
* Endpoints: `GET /api/operacoes/me` (histórico do usuário), `POST /api/operacoes/{id}/cancelar`,
  `GET /api/admin/operacoes` (filtros por tipo, status, usuário e período) e `POST /api/admin/operacoes/{id}/estornar`.
  O admin ganha a tela **Operações**.

### 5.5 Diagrama de estados – `RegistroOperacao`

![Diagrama de estados da operação](../uml/release3/f3_historico_operacoes/estados_operacao.png)

| Origem | Evento [guarda] | Destino | Ações |
|---|---|---|---|
| ● | `submeter(comando, solicitante)` | Registrada | gravar tipo, parâmetros, solicitante e data |
| Registrada | [agendada para data futura] | Pendente | — |
| Registrada | [imediata] | Em execução | `comando.executar()` |
| Pendente | `cancelar(solicitante)` [solicitante ∨ admin] | Cancelada | registrar quem cancelou (nada é movimentado) |
| Pendente | `when(agora ≥ dataAgendada)` | Em execução | job do agendador |
| Em execução | [regras atendidas] | Efetivada | vincular a `Transacao`; registrar `dataExecucao` |
| Em execução | [regra violada] | Falhou | rollback; registrar o motivo |
| Efetivada | `estornar(admin, motivo)` [`podeEstornar()`] | Estornada | executar o comando compensatório e vincular o ESTORNO à original |

### 5.6 Diagrama de visão geral – fluxo de registro, cancelamento e estorno

![Visão geral do histórico e reversão](../uml/release3/f3_historico_operacoes/visao_geral_operacoes.png)

O solicitante pede uma operação; o controller cria o comando concreto e o entrega ao *invoker*, que grava o
registro. Se a operação for agendada, ela fica *Pendente*, e o fluxo alternativo de desistência leva a *Cancelada*
sem nenhuma movimentação. Quando a operação é imediata, ou quando a data chega, o comando valida as regras e os
*receivers* movimentam os saldos. Se falhar, o registro vai para *Falhou* e o solicitante recebe o erro 422; se der
certo, fica *Efetivada* e aparece no histórico e no extrato. Na raia do **administrador**, um pedido de estorno passa
por `podeEstornar()`. Se não for permitido, o estorno é recusado; se for, o comando gera o `EstornoCommand`
compensatório, que faz a movimentação inversa (no caso de resgate, pela máquina de estados do F1), e a original fica
*Estornada*, sem que nada seja apagado.

### 5.7 Diagrama de classes do padrão

![Classes do padrão Command](../uml/release3/f3_historico_operacoes/classes_command.png)

---

## 6. Planejamento das próximas sprints

| Etapa | Conteúdo |
|---|---|
| Implementação F1 | `EstadoResgate` e os 5 estados, migração do enum, `ExpiracaoResgateJob`, testes de todas as transições válidas e inválidas |
| Implementação F2 | `CategoriaVantagem`, emissores e documentos, `RegistroEmissores`, aba Cupons, testes por categoria e de categoria sem emissor |
| Implementação F3 | `OperacaoMoeda` e comandos, `GerenciadorOperacoes`, `RegistroOperacao`, envio agendado, tela Operações, testes de cancelamento e estorno |
| Integração | testes ponta a ponta (resgate → documento → confirmação/cancelamento → estorno), deploy no Render/Vercel e atualização dos diagramas de classes, componentes e ER |

## 7. Arquivos desta entrega

| Arquivo | Conteúdo |
|---|---|
| `docs/entrega/Lab05S01_Moeda_Estudantil.pdf` | este documento em PDF |
| `docs/entrega/RELATORIO_Lab05S01.md` | este documento (fonte) |
| `docs/uml/release3/f1_ciclo_resgate/` | estados, visão geral e classes do F1 (`.dot` + `.png`) |
| `docs/uml/release3/f2_emissao_documentos/` | estados, visão geral e classes do F2 |
| `docs/uml/release3/f3_historico_operacoes/` | estados, visão geral e classes do F3 |
| `docs/entrega/scripts/gerar_diagramas_lab05.py`, `uml_dot.py` | geração dos diagramas (Graphviz) |
| `docs/entrega/scripts/gerar_pdf_lab05.py` | geração do PDF |
