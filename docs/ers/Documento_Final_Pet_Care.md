<!-- capa -->
# UNIVERSIDADE FEDERAL DE ITAJUBÁ – UNIFEI
### Instituto de Engenharia de Sistemas e Tecnologia da Informação
### ECOT11A – Laboratório de Engenharia de Software I

---

# ESPECIFICAÇÃO DE REQUISITOS DE SOFTWARE (ERS)
## Sistema Integrado de Gestão e Agendamento para Pet Shop Híbrido: Presencial e Móvel (*Pet Care*)

| | |
| :--- | :--- |
| **Docente** | Prof. Dr. Edvard Martins de Oliveira |
| **Discente / Autor** | Lucas Pires Pivoto — Matrícula 2024014435 |
| **Data de emissão** | 04 de dezembro de 2026 |
| **Versão** | **2.1.0** — Versão Final de Entrega (Aulas 7 e 8) |
| **Repositório** | https://github.com/LucasPivoto/PetShop |
| **Status** | MVP concluído e testado (CT01–CT13); dados no MongoDB Atlas |

---
<!-- /capa -->

## Sumário

**1** Prefácio · **2** Introdução · **3** Glossário · **4** Requisitos do Usuário · **5** Requisitos do Sistema · **6** Modelos do Sistema (UML) · **7** Arquitetura · **8** Planejamento do Desenvolvimento · **9** Projeto de Implementação · **10** Planos de Teste · **11** Evolução do Sistema · **12** Apêndice e Referências

---

## 1. Prefácio

**Objetivo.** Este documento é a Especificação de Requisitos de Software (ERS) do **Pet Care**, plataforma web de agendamento e gestão do pet shop **PetMóvel Itajubá**, que atende em loja física e em domicílio, por meio de uma unidade móvel (van). Segue a estrutura de Sommerville (Cap. 4) e as boas práticas da ISO/IEC/IEEE 29148. As versões 2.x consolidam a especificação com o MVP efetivamente entregue: persistência em **MongoDB Atlas**, testes executados (inclusive a conexão com o Atlas no computador do autor) e telas reais.

**Autor.** Lucas Pires Pivoto (matrícula 2024014435), responsável pelos requisitos, pela modelagem, pelo código e pelos testes, na disciplina ECOT11A – Laboratório de Engenharia de Software I, sob orientação do Prof. Dr. Edvard Martins de Oliveira.

**Público-alvo.** Avaliadores acadêmicos, que verificam o rigor metodológico e a coerência entre requisitos, modelos e código. Desenvolvedores, que usam o documento como especificação executável. Testadores, que partem dos critérios de aceitação. Gestores do pet shop, que validam as regras de negócio.

**Tabela 1 — Histórico de revisões**

| Versão | Data | Alteração | Responsável |
| :---: | :---: | :--- | :--- |
| 0.1.0 | 10/03/2026 | Elicitação inicial, entrevista com o cliente, definição do problema. | Lucas P. Pivoto |
| 0.2.0 | 24/03/2026 | Modelos UML: contexto, casos de uso, sequência, estados e classes. | Lucas P. Pivoto |
| 0.3.0 | 14/04/2026 | Arquitetura MVC, Kanban, tecnologias e matriz de testes preliminar. | Lucas P. Pivoto |
| 1.0.0 | 30/10/2026 | Entrega 1: especificação consolidada. | Lucas P. Pivoto |
| 1.1.0 | 16/11/2026 | Aula 6: MVP funcional em Flask/SQLite e telas implementadas. | Lucas P. Pivoto |
| 2.0.0 | 01/12/2026 | Aula 7: migração para MongoDB Atlas; senhas em BCrypt; e-mail duplicado com HTTP 409; RF07 redefinido como central de notificações; máquina de estados e classes atualizadas; testes CT01–CT12; documento condensado. | Lucas P. Pivoto |
| **2.1.0** | **04/12/2026** | **Entrega final (Aula 8):** CT13 executado no MongoDB Atlas, com prints (Figuras 19–22); três defeitos da revisão final corrigidos (Tabela 9); 360 testes; banco de demonstração no `.env.example`; README testado do zero; Kanban atualizado; atendimento ao roteiro (Tabela 10). | Lucas P. Pivoto |

## 2. Introdução

**2.1 Contexto.** O mercado *pet* cresce com forte demanda por comodidade. O atendimento domiciliar (*mobile grooming*), feito em vans equipadas, convive com a loja física, o que cria uma operação híbrida difícil de coordenar.

**2.2 Problema.** O PetMóvel Itajubá agendava por aplicativos de mensagem e planilhas, o que causava quatro problemas:

1. Conflitos de horário nas baias e na van.
2. Atendimentos marcados em bairros fora da rota da van.
3. Demora em responder e perda de clientes.
4. Falta de transparência sobre a situação de cada atendimento.

**2.3 Objetivos.** Oferecer uma plataforma web em que o tutor agenda serviços na loja ou em domicílio, com o preço calculado por porte e a viabilidade validada em tempo real. Prover à equipe um painel único para conduzir a agenda do dia. Objetivos específicos:

- Catálogo com preço por porte (Pequeno, Médio, Grande).
- Bloqueio automático de conflitos e de bairros fora da cobertura.
- Ciclo de vida do atendimento controlado por uma máquina de estados.
- Notificações ao tutor a cada mudança de status.
- Dados persistidos em nuvem (MongoDB Atlas), acessíveis de qualquer máquina.

**2.4 Escopo e limites do MVP.** O MVP inclui:

- Cadastro e autenticação; perfil do tutor e pets.
- Catálogo, agendamento híbrido e validação de cobertura por bairro.
- Painel do prestador com máquina de estados.
- Central de notificações e gestão de serviços, bairros, vans e baias.

Ficam **fora**:

- Pagamento online: o sistema só registra Dinheiro, Cartão ou PIX, pagos na entrega.
- Rastreamento GPS da van e roteirização automática.
- Envio de e-mail por SMTP (ver Seção 11).
- Folha de pagamento e contabilidade.

## 3. Glossário

**Tabela 2 — Termos do domínio**

| Termo | Definição |
| :--- | :--- |
| Tutor / Cliente | Pessoa cadastrada, dona de um ou mais pets, que solicita agendamentos. |
| Prestador / Equipe | Colaborador que opera o painel e conduz os atendimentos. |
| Unidade Móvel | Van equipada para banho e tosa no endereço do tutor, restrita aos bairros de cobertura. |
| Posto Fixo (Baia) | Estação de atendimento na loja física. |
| Porte | Pequeno, Médio ou Grande; define o multiplicador de preço (1,0 · 1,25 · 1,5). |
| Janela de conflito | Intervalo de 1 hora em que dois atendimentos ativos disputam o mesmo recurso. |
| Bairro de cobertura | Bairro de Itajubá-MG em que a van atende; pode ser ativado ou desativado. |
| MongoDB Atlas | Serviço gerenciado em nuvem do banco de documentos MongoDB; o MVP usa o *cluster* gratuito M0. |
| Documento / Coleção | Registro em formato BSON/JSON (documento) e o conjunto de registros do mesmo tipo (coleção). |
| BCrypt | Função de *hash* de senhas com *salt* e custo ajustável (custo 12 no MVP). |
| CSRF | Ataque que forja requisições; bloqueado por um *token* em todo formulário. |

## 4. Requisitos do Usuário

**Cliente / Tutor**

- **RU01 – Consulta livre.** Ver serviços, preços por porte e bairros atendidos sem precisar de cadastro.
- **RU02 – Cadastro só na hora de agendar.** O login é pedido apenas ao formalizar a reserva.
- **RU03 – Escolha do canal.** Optar entre loja física e domicílio, sabendo na hora se o bairro é atendido.
- **RU04 – Acompanhamento.** Ver o status de cada agendamento, receber um aviso a cada mudança e consultar o histórico.

**Equipe / Prestador**

- **RU05 – Agenda e roteiro do dia.** Visão cronológica dos atendimentos, com endereço, dados do tutor e alertas do pet.
- **RU06 – Condução do atendimento.** Avançar o status com um clique, sem saltar etapas.
- **RU07 – Cadastros operacionais.** Manter serviços, preços, bairros, vans e baias sem depender do desenvolvedor.

## 5. Especificação de Requisitos do Sistema

**Tabela 3 — Requisitos funcionais** (prioridade MoSCoW; todos implementados e verificados nos casos de teste da Seção 10)

| Código | Requisito | Prior. | Critério de aceitação | CT |
| :---: | :--- | :---: | :--- | :---: |
| **RF01** | Catálogo de serviços com preço base, duração e multiplicador por porte; preço por porte recalculado na tela do agendamento. | Must | Valores lidos do banco; total atualizado sem recarregar a página e igual ao gravado pelo servidor. | CT08 |
| **RF02** | Cadastro e edição de tutores (nome, e-mail, senha, telefone, endereço, bairro). | Must | Campos obrigatórios validados; e-mail duplicado recusado com **HTTP 409**; senha nunca em texto puro. | CT06, CT07 |
| **RF03** | Cadastro de vários pets por tutor (nome, espécie, porte, restrições médicas). | Must | Relação 1:N; pet com agendamentos não pode ser excluído; pet alheio inacessível (404). | CT07, CT09 |
| **RF04** | Agendamento híbrido (loja ou domicílio) com um ou mais serviços, data, hora e forma de pagamento, com bloqueio de conflitos. | Must | Datas passadas e horários sem recurso livre recusados; registro criado como **Pendente**. | CT01, CT02, CT05 |
| **RF05** | Validação territorial: domicílio só em bairro de cobertura ativo. | Must | Bairro inativo bloqueado na tela e no servidor, com sugestão da loja física. | CT03 |
| **RF06** | Painel do prestador com indicadores do dia, filtros por data e modalidade e ações da máquina de estados. | Must | Só as transições válidas aparecem; transição forjada é recusada no servidor. | CT04 |
| **RF07** | Notificação transacional ao tutor a cada criação ou mudança de status, na central de notificações (sino com contador). | Should | Mensagem gravada com o novo status; listagem só do próprio usuário. | CT04 |
| **RF08** | Histórico de atendimentos concluídos e cancelados por tutor. | Should | Acesso restrito ao tutor dono e à equipe. | CT04, CT09 |
| **RF09** | Gestão de serviços, bairros de cobertura, unidades móveis e postos fixos (CRUD e ativar/desativar). | Should | Alterações refletem na home e no agendamento; registro em uso não pode ser excluído. | CT11 |
| **RF10** | Alocação automática de van ou baia livre ao confirmar. | Must | Recurso alocado sem sobreposição na janela de 1 h; sem recurso livre, a confirmação é recusada. | CT04, CT05 |

**Tabela 4 — Requisitos não funcionais** (ISO/IEC 25010)

| Código | Categoria | Requisito e métrica | Verificação e resultado |
| :---: | :--- | :--- | :--- |
| **RNF01** | Desempenho | Resposta do servidor inferior a 2,0 s (p95) nas rotas principais. | Medido em ambiente local com MongoDB 7: p95 de 5 ms (home), 13 ms (painel) e 5 ms (`/api/horarios`). Com o Atlas, soma-se a latência de rede de cada consulta. Teste de carga com 50 usuários previsto para a fase de produção. |
| **RNF02** | Segurança | Senhas com BCrypt, custo de no mínimo 10; token CSRF em todo POST; redirecionamento só para caminhos locais. | Atendido: BCrypt com custo 12 (`$2b$12$…`), verificado nos testes e no banco (Fig. 18). |
| **RNF03** | Usabilidade | Layout responsivo de 360 a 1920 px, sem perda de função. | Atendido: navegador em 390 px e 1280 px, sem rolagem horizontal (CT12). |
| **RNF04** | Confiabilidade | Dados em serviço gerenciado e acessível de qualquer máquina. | Atendido (CT13): *cluster* M0 `petcareApp` (AWS, MongoDB 8.0) acessível de qualquer IP (0.0.0.0/0), com os dados confirmados no Atlas (Figuras 19–22). O M0 não tem SLA; a meta de 99% vale para a produção (Seção 11). |
| **RNF05** | Portabilidade | Execução local só com Python 3.10+: `pip install -r requirements.txt` e `python app.py`. | Atendido: testado em Python 3.10 e 3.13, no Linux e no Windows do autor (CT13); troca automática de porta quando a 5000 está bloqueada. |

## 6. Modelos do Sistema (UML)

### 6.1 Modelo de contexto

O sistema é acessado por navegador pelos dois atores. Sua única dependência de dados é o MongoDB Atlas, alcançado pelo driver PyMongo sobre TLS (Figura 1). O MVP não envia e-mails, então o servidor SMTP da v1 sai do contexto.

![Figura 1 — Modelo de contexto|86](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/uml_fig01_contexto.png)

### 6.2 Diagrama de casos de uso

![Figura 2 — Diagrama de casos de uso|84](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/uml_fig02_casos_uso.png)

**UC04 – Solicitar agendamento** (caso central)

- **Ator:** cliente autenticado (inclui UC02).
- **Fluxo principal:**
  1. Escolhe o pet; a tela mostra o porte e recalcula os preços.
  2. Marca os serviços; total e duração são somados em tempo real.
  3. Escolhe a modalidade e, se domicílio, o bairro e o endereço.
  4. Escolhe a data; o sistema consulta os horários livres (`/api/horarios`).
  5. Escolhe horário e forma de pagamento e confirma.
  6. O servidor revalida tudo, verifica o conflito e grava o agendamento **Pendente** com uma notificação.
- **Exceções:**
  - Bairro inativo: alerta e botão bloqueado, com sugestão da loja física.
  - Horário sem van ou baia livre: mensagem pedindo outro horário.
  - Dados adulterados (preço, pet alheio, hora quebrada): recusa com HTTP 400.

### 6.3 Diagrama de sequência — solicitar agendamento

![Figura 3 — Diagrama de sequência do agendamento|80](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/uml_fig03_sequencia.png)

O total mostrado na tela (passo 2) usa a mesma regra de centavos inteiros do servidor. O valor enviado pelo navegador é ignorado e recalculado em `criar_agendamento()` (passo 10). A verificação de conflito (passo 12) conta, na coleção `agendamentos`, os atendimentos ativos da modalidade a menos de 1 hora do horário pedido, e compara esse número com os recursos ativos.

### 6.4 Diagrama de máquina de estados — ciclo de vida do agendamento

![Figura 4 — Máquina de estados do agendamento|100](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/uml_fig04_estados.png)

As transições vêm de uma única tabela (`TRANSICOES` em `services.py`), usada tanto para exibir os botões quanto para validar cada pedido no servidor. A v2.0.0 incorpora o estado **Em Deslocamento**, exclusivo do domicílio, e o cancelamento pelo tutor nos estados Pendente e Confirmado. **Concluído** e **Cancelado** são finais.

### 6.5 Diagrama de classes e modelo de documentos

![Figura 5 — Diagrama de classes|100](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/uml_fig05_classes.png)

Cada classe corresponde a uma **coleção** do MongoDB (Tabela 5). Cliente e Prestador são unificados em `Usuario`, com o atributo `perfil`. A antiga tabela associativa `AgendamentoServico` virou o subdocumento `ItemAgendamento`, **embutido** em cada agendamento. Ele guarda uma cópia do nome, do preço aplicado e da duração do serviço, para o histórico não mudar se o catálogo for alterado. As demais associações são referências por id inteiro (`cliente_id`, `pet_id`…). A integridade que o banco relacional garantia por chaves estrangeiras passa a ser verificada em `services.py` e nas rotas: dono do pet, recurso existente e exclusão bloqueada de registros em uso.

**Tabela 5 — Coleções do banco `petcare` no MongoDB Atlas**

| Coleção | Campos principais | Índices / observações |
| :--- | :--- | :--- |
| `usuarios` | nome, email, senha_hash, telefone, endereco_completo, bairro, perfil | `email` **único** |
| `pets` | cliente_id, nome, especie, porte, restricoes_medicas | `cliente_id` |
| `servicos` | nome_servico, descricao, preco_base, duracao_minutos | — |
| `bairros_cobertura` | nome_bairro, ativo | busca sem distinguir maiúsculas |
| `unidades_moveis` / `postos_fixos` | modelo, placa, profissional / identificacao_mesa, responsável; ativo | — |
| `agendamentos` | cliente_id, pet_id, data_hora, tipo_atendimento, endereço, bairro, status, forma_pagamento, valor_total, unidade_movel_id, posto_fixo_id, **itens[]**, criado_em | (tipo, data_hora, status); (cliente_id, data_hora) |
| `notificacoes` | usuario_id, mensagem, lida, criada_em | (usuario_id, lida) |
| `contadores` | sequência por coleção | gera os ids numéricos (“Agendamento #5”) |

## 7. Arquitetura do Sistema

O sistema segue o padrão **MVC em três camadas**, numa aplicação Flask com renderização no servidor (Figura 6). Entre o *Controller* e o *Model* há uma **camada de serviços** (`services.py`) com todas as regras de negócio, independente de HTTP. Isso permite testá-las isoladamente e mantém as rotas enxutas: validar a entrada, chamar o serviço e responder.

![Figura 6 — Arquitetura em camadas com MongoDB Atlas|52](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/uml_fig06_arquitetura.png)

- **View.** Treze templates Jinja2 herdando `base.html` (navegação por perfil, sino de notificações, avisos) com Tailwind CSS via CDN. O `static/app.js`, em JavaScript nativo, faz o agendamento reativo: preços por porte, total e duração, bloqueio de bairro e consulta de horários via `fetch`.
- **Controller.** O `app.py` contém:
  - a fábrica `create_app()`, que lê o `.env`, conecta ao banco, cria os índices e roda o *seed* se o banco estiver vazio;
  - os decoradores de acesso por perfil e a proteção CSRF;
  - as rotas públicas, do cliente, do painel e da gestão.
- **Model.** O `models.py` encapsula o driver **PyMongo**: entidades, conversão objeto–documento, ids sequenciais e índices. A string `MONGODB_URI` aponta para o *cluster* Atlas; sem ela, o sistema usa um MongoDB em memória (`mongomock`), o que permite executar o projeto mesmo sem rede.

**Por que MongoDB Atlas.** É um banco gerenciado e gratuito (M0), acessível pelo avaliador de qualquer máquina sem instalar servidor. O modelo de documentos expressa naturalmente o agendamento com seus itens embutidos. A troca para Atlas também cumpre o item “integração com serviços de terceiros” do nível avançado do roteiro. O sistema acessa o Atlas com um usuário de banco que tem apenas o papel `readWrite` no banco `petcare`, sem permissões administrativas no *cluster*. O custo dessa escolha é que a integridade referencial fica a cargo da aplicação, e a contagem de conflito não é transacional: uma corrida entre dois pedidos simultâneos é improvável no MVP e está tratada na Seção 11.

## 8. Planejamento do Desenvolvimento

O projeto adotou **Scrumban**: iterações quinzenais (Scrum) com fluxo visual Kanban (*Backlog → A Fazer → Em Execução → Revisão/Testes → Concluído*) e limite de trabalho em andamento. Os cartões concluídos podem ser rastreados no histórico de *commits* semânticos do repositório (`feat`, `fix`, `test`, `docs`): https://github.com/LucasPivoto/PetShop/commits/main.

**Tabela 6 — Sprints**

| Sprint | Meta | Entregáveis | Situação |
| :---: | :--- | :--- | :---: |
| 1 | Fundação | Modelo de dados, cadastro de tutor e pets, validações. | Concluída |
| 2 | Loja física e painel | Agendamento presencial sem conflito, painel do prestador. | Concluída |
| 3 | Domicílio | Cobertura por bairro, máquina de estados, alocação de van. | Concluída |
| 4 | Comunicação e testes | Central de notificações, histórico, suíte pytest, README. | Concluída |
| 5 (Aulas 7–8) | Nuvem e entrega final | Migração para MongoDB Atlas, BCrypt, roteiro de sistema no navegador, revisão final com correções, CT13 no Atlas, README v2, este documento. | Concluída |

![Figura 7 — Quadro Kanban ao final da Sprint 5|88](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/kanban_sprint5.png)

## 9. Projeto de Implementação

### 9.1 Pilha tecnológica

**Tabela 7 — Tecnologias do MVP**

| Componente | Tecnologia | Justificativa |
| :--- | :--- | :--- |
| Linguagem | Python 3.10+ | Execução direta, sem *build*; simples de avaliar. |
| Framework web | Flask 3.1 + Jinja2 | Rotas, sessão assinada e mensagens nativas; escape automático contra XSS. |
| Banco de dados | **MongoDB Atlas** (*cluster* M0, banco `petcare`) | Banco de documentos gerenciado em nuvem, acessível de qualquer máquina. |
| Driver / acesso a dados | **PyMongo 4** (driver oficial), sem ODM | Controle direto das consultas e índices; camada própria fina em `models.py`. |
| Configuração | python-dotenv (`.env`) + certifi (TLS) | `MONGODB_URI` fora do código; certificados do Atlas também no Windows. |
| Segurança | **bcrypt** (custo 12) e *token* CSRF | Atende ao RNF02. |
| Interface | Tailwind CSS (CDN), fonte Nunito, JavaScript nativo | Responsivo sem etapa de *build*. |
| Testes | pytest + mongomock; Playwright (roteiro no navegador) | Unidade/integração em memória ou contra MongoDB real; sistema ponta a ponta. |
| Versionamento | Git + GitHub | https://github.com/LucasPivoto/PetShop |

### 9.2 Estrutura do repositório

```
PetShop/                         https://github.com/LucasPivoto/PetShop
├── README.md                    proposta, execução, Atlas, credenciais e roteiro de teste
├── requirements.txt             Flask, pymongo, mongomock, bcrypt, python-dotenv, certifi, pytest
├── .env.example                 modelo do .env, com a MONGODB_URI do banco de demonstração no Atlas
├── app.py                       create_app(), conexão, autenticação, CSRF e rotas (Controller)
├── models.py                    PyMongo: entidades, coleções, índices e ids (Model)
├── services.py                  regras de negócio: preço, cobertura, horários, estados
├── seed.py                      dados de Itajubá-MG; automático ou "python seed.py --resetar"
├── static/app.js                agendamento reativo (JavaScript nativo)
├── templates/                   13 telas Jinja2 (View)
├── tests/                       12 módulos pytest + conftest.py (360 testes)
│   └── e2e/roteiro_sistema.js   roteiro CT00–CT12 no navegador (Playwright)
└── docs/                        desenho, plano e imagens desta documentação (docs/img)
```

**Execução** (detalhada no README):

1. `pip install -r requirements.txt`
2. Copiar `.env.example` para `.env` (já traz a `MONGODB_URI` do banco de demonstração no Atlas).
3. `python app.py` e abrir o endereço exibido no terminal.

Credenciais (senha `123456`): `admin@petmovel.com` (prestador), `cliente@teste.com` e `maria@teste.com` (clientes).

**Banco de demonstração.** A string do `.env.example` é pública de propósito, para que o avaliador rode o sistema sem criar conta no Atlas. Ela usa o usuário `petcare_app`, que só lê e grava o banco `petcare`. Se os dados forem alterados por terceiros, `python seed.py --resetar` recria o conjunto de demonstração.

### 9.3 Telas do MVP em funcionamento

As telas abaixo foram capturadas durante a execução do roteiro de testes da Seção 10, com o sistema persistindo os dados num servidor MongoDB 7.

![Figura 8 — Página inicial pública: modalidades, bairros atendidos e catálogo (RF01, RU01)|78](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig06_home.png)

![Figura 9 — Login com contas de demonstração (RF02)|49](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig07_login.png)
![Figura 10 — Meus pets: alerta de restrição e contagem de atendimentos (RF03)|49](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig08_pets.png)

![Figura 11 — Agendamento reativo: preços por porte e total em tempo real (RF01, RF04)|80](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig09_agendar.png)

![Figura 12 — Bairro fora da cobertura bloqueado, com sugestão da loja física (RF05)|86](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig10_bairro_bloqueado.png)

![Figura 13 — Painel do prestador: indicadores, filtros, alerta de restrição, recursos alocados e ações válidas (RF06, RF10)|86](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig13_painel_estados.png)

![Figura 14 — Histórico do tutor (RF08)|49](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig11_historico.png)
![Figura 15 — Central de notificações (RF07)|49](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig15_notificacoes.png)

![Figura 16 — Gestão de bairros de cobertura (RF09)|66](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig14_gestao.png)
![Figura 17 — Página inicial em 390 px (RNF03)|26](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig16_celular.png)

## 10. Planos de Teste e Garantia da Qualidade

### 10.1 Estratégia

| Nível | Ferramenta | O que cobre | Resultado |
| :--- | :--- | :--- | :--- |
| Unidade e integração | pytest (12 módulos) | Preço por porte e igualdade tela × servidor; disponibilidade; a matriz completa de status × ação da máquina de estados; permissões; *seed*; coleções e índices; BCrypt; rotas HTTP; entradas hostis (ids gigantes, datas extremas, CSRF, *open redirect*). Cada teste usa um banco próprio, apagado ao final. | **360 de 360 aprovados**, tanto em memória (mongomock) quanto contra um servidor **MongoDB 7.0** real. |
| Sistema (ponta a ponta) | Playwright + Chromium | Roteiro CT00–CT12 executado pelo navegador como um usuário real, com a aplicação conectada ao MongoDB. | **44 de 44 verificações aprovadas** em 01/12 e de novo em 04/12/2026, sem erros de JavaScript e sem respostas HTTP 500. |
| Integração com a nuvem | Execução manual no Windows do autor + MongoDB Atlas | Conexão pela string do `.env.example`, *seed* no Atlas, login, agendamento e confirmação gravados no *cluster* M0. | Aprovado: CT13 (Figuras 19–22). |
| Persistência | Consulta direta ao banco | Coleções, documentos, itens embutidos e *hash* BCrypt gravados; dados preservados após reiniciar o servidor. | Aprovado (Figura 18). |

### 10.2 Matriz de casos de teste

**Tabela 8 — Casos de teste de sistema** (CT01–CT12 executados em 01/12/2026 e repetidos em 04/12/2026; CT13 em 04/12/2026)

| ID | Cenário (requisitos) | Procedimento | Resultado obtido | Status |
| :---: | :--- | :--- | :--- | :---: |
| **CT01** | Campos obrigatórios no agendamento (RF04) | Abrir Agendar sem marcar serviço; forçar POST sem serviço. | Botão Confirmar bloqueado com o aviso “Selecione ao menos um serviço”; servidor responde 400 e nada é gravado. | Executado e aprovado |
| **CT02** | Agendamento em horário livre (RF04) | Domicílio (BPS) às 10:00 e loja às 14:00 do dia seguinte. | Dois agendamentos criados como **Pendente**, visíveis em Meus Agendamentos e no painel. | Executado e aprovado |
| **CT03** | Bairro fora da cobertura (RF05) | Escolher Domicílio + Cruzeiro (inativo); forçar POST. | Alerta “ainda não atende o bairro Cruzeiro… agende na loja física”, botão bloqueado; servidor responde 400. | Executado e aprovado |
| **CT04** | Ciclo de vida e notificações (RF06–RF08, RF10) | Prestador: confirmar → iniciar deslocamento → chegada → finalizar; loja: confirmar; POST forjado Pendente → Concluído. | Van alocada ao confirmar; 4 transições aplicadas; na loja não há “deslocamento” e a Baia 01 é alocada; transição forjada recusada (“Ação não permitida”). O tutor vê o atendimento no histórico e a notificação “Status: Concluído”. | Executado e aprovado |
| **CT05** | Conflito de horário (RF04, RF10) | Outra tutora tenta a van no mesmo horário já reservado. | Horário aparece riscado; POST forçado recusado: “Não há unidade móvel disponível nesse horário”. | Executado e aprovado |
| **CT06** | Autenticação segura (RF02, RNF02) | Senha errada; cadastro com e-mail existente em maiúsculas. | “E-mail ou senha inválidos”; cadastro duplicado recusado com **HTTP 409**; senhas gravadas como `$2b$12$…`. | Executado e aprovado |
| **CT07** | Perfil e CRUD de pets (RF02, RF03) | Editar telefone; criar, editar e excluir o pet “Pipoca”; tentar excluir Thor. | Perfil salvo; Pipoca criado, alterado para Médio e excluído; Thor, que tem agendamentos, não pode ser excluído. | Executado e aprovado |
| **CT08** | Preço por porte (RF01) | Banho + Unhas para Thor (Grande) e para Bob (Médio). | Total de R$ 105,00 e R$ 87,50 na tela, iguais aos valores gravados. | Executado e aprovado |
| **CT09** | Controle de acesso (RF03, RF08) | Cliente abre `/painel` e o pet de outra tutora. | Redirecionado para fora do painel; pet alheio responde 404. | Executado e aprovado |
| **CT10** | Persistência no MongoDB (RNF04) | Reiniciar o servidor e consultar o banco. | Seed não reexecutado; 6 agendamentos, 11 notificações e itens embutidos preservados (Figura 18). | Executado e aprovado |
| **CT11** | Gestão de cobertura (RF09) | Ativar Cruzeiro na Gestão e abrir a home. | Cruzeiro passa a ser listado e aceito; desativado de novo ao final. | Executado e aprovado |
| **CT12** | Responsividade (RNF03) | Home, login e painel em 390 px. | Nenhuma rolagem horizontal; menu recolhível funcional. | Executado e aprovado |
| **CT13** | Conexão com o MongoDB Atlas (RNF04, RNF05) | No Windows do autor: copiar `.env.example` para `.env` e rodar `python app.py`; entrar como cliente e como prestador; criar um agendamento na loja e confirmá-lo; consultar o *cluster* no Atlas. | Terminal exibiu “Conectado ao MongoDB (banco 'petcare')” (Fig. 20); na primeira execução, o *seed* criou os dados no *cluster* vazio, e o banco `petcare` tem as 9 coleções (Fig. 21). O agendamento #5 (loja) nasceu Pendente e, confirmado pelo prestador, foi gravado como Confirmado com a Baia 01; o #4 (domicílio) recebeu a van (Fig. 22). | Executado e aprovado |

![Figura 18 — Dados gravados no MongoDB após o roteiro de testes (coleções, agendamento com itens embutidos e hash BCrypt)|58](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig17_mongodb.png)

**Evidências do CT13 no MongoDB Atlas.** As Figuras 19 a 22 foram capturadas no computador do autor em 04/12/2026.

![Figura 19 — Cluster M0 petcareApp ativo no MongoDB Atlas (AWS, MongoDB 8.0)|84](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig18_atlas_cluster.png)

![Figura 20 — Terminal no Windows: .env copiado do .env.example e sistema conectado ao banco petcare no Atlas|80](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig19_atlas_terminal.png)

![Figura 21 — Coleções do banco petcare no Atlas, com os documentos do seed e dos testes|86](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig20_atlas_colecoes.png)

![Figura 22 — Agendamentos confirmados no Atlas: van alocada ao #4 e Baia 01 ao #5 (o Atlas exibe o horário local com o sufixo UTC)|62](https://raw.githubusercontent.com/LucasPivoto/PetShop/main/docs/img/fig21_atlas_agendamentos.png)

### 10.3 Defeitos encontrados e corrigidos na revisão final

A revisão completa do código e os testes contra um MongoDB com autenticação revelaram três defeitos, corrigidos antes da entrega. Cada correção ganhou um teste de regressão (de 356 para 360 testes).

**Tabela 9 — Defeitos da revisão final**

| ID | Defeito | Impacto | Correção e verificação |
| :---: | :--- | :--- | :--- |
| **D1** | `python seed.py --resetar` usava `dropDatabase`, ação que o papel `readWrite` do usuário do Atlas não concede. | Recriar os dados de demonstração falhava no Atlas. | As coleções passaram a ser apagadas uma a uma (`dropCollection`). Num MongoDB 7.0 com usuário só `readWrite`, a versão antiga falhou com “not authorized” e a corrigida recriou os dados. |
| **D2** | `MONGODB_URI` com marcadores do modelo (`<senha>`, `<cluster>`) ou com senha contendo `@` ou `:` sem codificação gerava um *traceback* do driver. | O usuário não sabia o que corrigir no `.env`. | O sistema agora para com uma mensagem que diz o que trocar. Dois testes de regressão. |
| **D3** | Renomear um bairro na Gestão impedia confirmar os agendamentos pendentes daquele bairro. | Confirmação recusada como “fora da área de cobertura”. | Os agendamentos em andamento passam a usar o novo nome; o histórico guarda o nome da época. Teste de regressão. |

## 11. Evolução do Sistema

1. **Mensageria multicanal.** Envio por e-mail (SMTP, como previsto na v1 do RF07) e WhatsApp Business, a partir da coleção `notificacoes`.
2. **Pagamentos digitais.** Integração com *gateway* (PIX/cartão) via *webhooks*.
3. **Roteirização e rastreamento.** APIs de mapas para ordenar as visitas da van e acompanhar o deslocamento em tempo real.
4. **Prontuário do pet.** Vacinas, alergias e histórico clínico.
5. **Produção.**
   - Implantação web (por exemplo, Render) com `SECRET_KEY` própria.
   - *Cluster* Atlas pago (M10+), com réplicas e SLA de 99,95%.
   - Transações multi-documento para eliminar a corrida na reserva de horário.
   - CI no GitHub Actions rodando a suíte contra um banco de teste.

## 12. Apêndice e Referências

**12.1 Rastreabilidade.**

- RU01 → RF01 → Fig. 8 → CT08
- RU02 → RF02 → Fig. 9 → CT06
- RU03 → RF04, RF05 → Fig. 11–12 → CT01–CT03, CT05
- RU04 → RF07, RF08 → Fig. 14–15 → CT04
- RU05, RU06 → RF06, RF10 → Fig. 13 → CT04
- RU07 → RF09 → Fig. 16 → CT11
- RNF04, RNF05 → Fig. 19–22 → CT13

**12.2 Atendimento ao roteiro do projeto.**

**Tabela 10 — Onde cada item do roteiro é atendido**

| Item do roteiro | Onde está atendido |
| :--- | :--- |
| Entrega 1: Documento de Software nas 12 seções de Sommerville (Cap. 4) | Seções 1 a 12 deste documento |
| Diagramas UML obrigatórios: casos de uso, classes, sequência e máquina de estados | Figuras 2, 5, 3 e 4 (contexto e arquitetura nas Figuras 1 e 6) |
| Quadro Kanban | Figura 7 e histórico de *commits* do repositório |
| Entrega 2: repositório com README (autor, descrição e passo a passo de execução) | https://github.com/LucasPivoto/PetShop (README, seções 1 a 5) |
| Nível básico: cadastro e login, interface do fluxo central, funcionalidade primária | RF02 e RF04; Figuras 9 e 11; CT01, CT02 e CT06 |
| Nível intermediário: edição de perfil, persistência de dados, CRUD das entidades | RF02, RF03 e RF09; MongoDB Atlas; CT07, CT10, CT11 e CT13 |
| Nível avançado: regras automatizadas, integração com terceiros, *dashboard* e notificações | Preço por porte, cobertura e conflito (RF01, RF05, RF10); MongoDB Atlas (CT13); painel e notificações (RF06, RF07; Figuras 13 e 15) |

**12.3 Referências.**

- SOMMERVILLE, I. *Engenharia de Software*. 10. ed. Pearson, 2019 (Cap. 4 e 6).
- PRESSMAN, R.; MAXIM, B. *Engenharia de Software*. 8. ed. AMGH, 2016.
- BOOCH, G.; RUMBAUGH, J.; JACOBSON, I. *The Unified Modeling Language User Guide*. 2. ed. Addison-Wesley, 2005.
- MONGODB INC. *MongoDB Manual* e *Atlas Documentation*. https://www.mongodb.com/docs.
- MONGODB INC. *PyMongo Documentation*. https://pymongo.readthedocs.io.
- PALLETS PROJECTS. *Flask Documentation 3.1*. https://flask.palletsprojects.com.

**12.4 Normas.**

- ISO/IEC/IEEE 29148:2018 (engenharia de requisitos)
- ISO/IEC 25010:2011 (qualidade de produto)
- OMG UML 2.5
