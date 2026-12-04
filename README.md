# Pet Care — PetMóvel Itajubá: Sistema de Gestão e Agendamento Híbrido

**Autor:** Lucas Pires Pivoto — **Matrícula:** 2024014435
**Disciplina:** ECOT11A – Laboratório de Engenharia de Software I (UNIFEI) — Prof. Edvard
**Entrega final:** MVP testável e documentação (versão 2.0.0, Aulas 7 e 8)
**Repositório:** https://github.com/LucasPivoto/PetShop

---

## 1. Proposta

O **Pet Care** é um sistema web que conecta tutores de animais de estimação ao
**PetMóvel Itajubá**, um pet shop de Itajubá-MG que atende em duas modalidades ao
mesmo tempo:

- **Loja física (presencial):** o tutor leva o pet até uma das baias do estabelecimento.
- **Domicílio (unidade móvel):** uma van equipada vai até o endereço do cliente,
  desde que o bairro esteja dentro da área de cobertura ativa.

O tutor cadastra os seus pets, monta o atendimento com um ou mais serviços e vê o
valor total na hora, calculado conforme o porte do animal. A equipe aprova a
solicitação, o sistema aloca automaticamente uma van ou baia livre, e o atendimento
avança por uma máquina de estados, com o cliente notificado a cada etapa. Os dados
ficam num banco **MongoDB Atlas** (nuvem).

## 2. Pré-requisitos

- **Python 3.10 ou superior** (não é preciso Node.js nem etapa de build).
- **Internet**: o Tailwind CSS e a fonte vêm de CDN, e o banco fica no MongoDB Atlas.

## 3. Como executar

```bash
git clone https://github.com/LucasPivoto/PetShop.git
cd PetShop
```

Crie e ative um ambiente virtual (recomendado):

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate          # Windows (PowerShell ou CMD)
source .venv/bin/activate       # Linux / macOS
```

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

### 3.1 Conectar ao MongoDB Atlas

A conexão é lida da variável `MONGODB_URI`, que o sistema carrega do arquivo `.env`
na raiz do projeto. Copie o modelo e cole nele a string do seu cluster:

```bash
copy .env.example .env          # Windows
cp .env.example .env            # Linux / macOS
```

- O `.env.example` traz só o **modelo** da string, com os marcadores `<usuario>`,
  `<senha>` e `<cluster>`. Se o `.env` ainda tiver esses marcadores, o sistema para
  ao iniciar e diz o que trocar.
- **Cluster no Atlas:** crie um cluster gratuito (M0) em https://cloud.mongodb.com,
  um usuário em *Database Access* (basta o papel `readWrite` no banco `petcare`) e
  libere o acesso em *Network Access*. Em *Database → Connect → Drivers → Python*,
  copie a string `mongodb+srv://...`, troque `<db_password>` pela senha e cole em
  `MONGODB_URI` no `.env`.
- Se a senha tiver caracteres como `@`, `:`, `/` ou `%`, eles precisam ser
  codificados na string (por exemplo, `@` vira `%40`); senhas só com letras e números
  dispensam isso.

Sem `MONGODB_URI`, o sistema ainda funciona: usa um MongoDB **em memória** e avisa
no terminal. Os dados, porém, se perdem ao encerrar.

### 3.2 Rodar

```bash
python app.py
```

O terminal mostra `Conectado ao MongoDB` e o endereço a abrir — normalmente
**http://127.0.0.1:5000**. Se o banco estiver vazio, o **seed automático** cria os
dados de demonstração de Itajubá-MG.

> **Porta 5000 bloqueada?** No Windows ela costuma ser reservada pelo sistema (erro
> "Foi feita uma tentativa de acesso a um soquete..."). O sistema detecta isso e sobe
> na próxima porta livre (8000, 8080 ou 5050), mostrando no terminal qual endereço
> abrir. Para escolher a porta: `$env:PORT = "8123"` (PowerShell) antes de rodar.

> **Erro "Não foi possível conectar ao MongoDB"?** Confira a senha na string, se o seu
> IP está liberado em *Network Access* e se o cluster não está pausado (clusters
> gratuitos pausam após longos períodos sem uso; basta clicar em *Resume* no Atlas).

### 3.3 Recriar os dados de demonstração

Os agendamentos de exemplo usam datas relativas ao dia em que foram criados. Para
recriá-los com as datas de hoje (apaga **tudo** o que houver no banco configurado):

```bash
python seed.py --resetar
```

## 4. Credenciais de teste

A senha de todas as contas é **`123456`**. Na tela de login, clique num dos e-mails
da caixa "Contas de demonstração" para preencher o formulário.

| Perfil | E-mail | Senha | Observação |
|---|---|---|---|
| Prestador (equipe) | `admin@petmovel.com` | `123456` | Painel operacional e gestão de cadastros |
| Cliente (tutor) | `cliente@teste.com` | `123456` | Bairro BPS · pets Thor (Cão, Grande, alergia a shampoo perfumado) e Bob (Cão, Médio) |
| Cliente (tutor) | `maria@teste.com` | `123456` | Bairro Centro · pet Luna (Gato, Pequeno) |

## 5. Roteiro de teste sugerido

1. **Home pública:** serviços, preços, bairros atendidos e depoimentos, sem login.
   "Agendar agora" leva ao login.
2. **Entre como `cliente@teste.com`** e abra **Agendar**.
3. Escolha **Thor** e marque **Banho Completo** e **Corte de Unhas**: o total é
   **R$ 105,00** (porte Grande, +50%). Troque para **Bob**: **R$ 87,50** (Médio, +25%).
4. Escolha **Domicílio** e o bairro **Cruzeiro**: aparece o alerta de área fora de
   cobertura e o botão de confirmar fica bloqueado. Troque para **BPS**.
5. Escolha data e horário livre (os ocupados aparecem riscados), a forma de pagamento,
   e confirme. O agendamento nasce **Pendente** em "Meus Agendamentos".
6. **Saia e entre como `admin@petmovel.com`.** Use "Próximo dia" no painel para chegar
   ao agendamento e clique em **Confirmar** (a van é alocada), **Iniciar deslocamento**,
   **Chegada no local** e **Finalizar procedimentos**.
7. Em **Gestão → Bairros de Cobertura**, ative o Cruzeiro: ele passa a aparecer na
   home e a ser aceito no agendamento.
8. **Volte como cliente:** o atendimento está no **Histórico** e o sino mostra as
   notificações de cada mudança de status.

## 6. Funcionalidades (níveis do roteiro)

| Nível | Implementado |
|---|---|
| **Básico** | Cadastro de tutores, login com sessão e senha em BCrypt; home pública com catálogo; fluxo central de agendamento híbrido. |
| **Intermediário** | Edição do perfil; persistência no MongoDB Atlas; CRUD de pets, serviços, bairros, unidades móveis e postos fixos. |
| **Avançado** | Preço dinâmico por porte (tela e servidor); validação de cobertura por bairro; bloqueio de conflito de horário com alocação automática de van/baia; máquina de estados com 6 status; dashboard do dia do prestador; notificações a cada mudança de status; integração com serviço de terceiros (MongoDB Atlas). |

## 7. Arquitetura

Aplicação **Flask** em camadas (MVC), renderizada no servidor com Jinja2, Tailwind CSS
via CDN e JavaScript sem framework. A persistência usa o driver oficial **PyMongo**
sobre um cluster **MongoDB Atlas**.

```
 Navegador (HTML + Tailwind + app.js)
        │  HTTP (formulários e /api/horarios em JSON)
        ▼
 app.py ── rotas, sessão, CSRF, controle de acesso          (Controller)
        │
 services.py ── preço, cobertura, horários, máquina de estados, notificações
        │
 models.py ── entidades + acesso a dados (PyMongo)           (Model)
        │  TLS · mongodb+srv
        ▼
 MongoDB Atlas ── banco "petcare"
```

| Arquivo | Responsabilidade |
|---|---|
| `app.py` | Fábrica do app, leitura do `.env`, conexão, autenticação, CSRF e rotas |
| `models.py` | Conexão com o MongoDB, entidades e índices |
| `services.py` | Regras de negócio, sem dependência de HTTP |
| `seed.py` | Dados de demonstração (automático com banco vazio, ou `--resetar`) |
| `templates/`, `static/app.js` | Telas Jinja2 e formulário reativo |
| `tests/` | Testes automatizados (pytest) e roteiro de sistema (`tests/e2e`) |
| `docs/` | Desenho, plano e prints usados na documentação |

### Coleções do banco `petcare`

| Coleção | Conteúdo |
|---|---|
| `usuarios` | Clientes e prestadores (e-mail com índice único, senha em BCrypt) |
| `pets` | Pets do tutor (`cliente_id`), espécie, porte e restrições médicas |
| `servicos` | Catálogo: nome, descrição, preço base e duração |
| `bairros_cobertura` | Bairros de Itajubá atendidos pela van (ativo/inativo) |
| `unidades_moveis` / `postos_fixos` | Vans e baias da loja (ativo/inativo) |
| `agendamentos` | Reserva com status, valores e os serviços **embutidos** (`itens`), com cópia do nome, preço aplicado e duração |
| `notificacoes` | Avisos ao tutor a cada mudança de status |
| `contadores` | Sequência dos ids numéricos (ex.: "Agendamento #5") |

### Máquina de estados do agendamento

| De | Para | Quem | Condição |
|---|---|---|---|
| — | Pendente | Cliente | ao solicitar |
| Pendente | Confirmado | Prestador | bairro coberto (se domicílio) e van/baia livre, alocada automaticamente |
| Pendente | Cancelado | Prestador (recusa) ou Cliente | — |
| Confirmado | Em Deslocamento | Prestador | só domicílio |
| Confirmado | Em Atendimento | Prestador | só loja física |
| Confirmado | Cancelado | Cliente ou Prestador | — |
| Em Deslocamento | Em Atendimento | Prestador | chegada no local |
| Em Atendimento | Concluído | Prestador | — |

**Concluído** e **Cancelado** são estados finais. Qualquer combinação fora da tabela é
recusada no servidor, mesmo que a requisição seja forjada.

### Regras de cálculo e de conflito

- **Preço:** preço base × multiplicador do porte (Pequeno 1,0 · Médio 1,25 · Grande 1,5),
  somado sobre os serviços. A tela mostra o total em tempo real e o servidor recalcula,
  ignorando qualquer valor enviado; os dois lados contam em centavos inteiros.
- **Horários:** horas cheias das 08:00 às 17:00. Cada horário comporta tantos
  atendimentos ativos quantos recursos ativos da modalidade existirem (1 van e 2 baias
  no seed), com janela de conflito de 1 hora.
- **Cobertura:** o bairro do domicílio precisa estar ativo, ao agendar e ao confirmar.
- **Antecedência:** horário futuro, com no máximo um ano de antecedência.

## 8. Testes

Testes automatizados (unidade e integração das rotas, com banco isolado por teste):

```bash
python -m pytest -q
```

Por padrão usam um MongoDB em memória. Para rodá-los contra um MongoDB de verdade,
defina `TEST_MONGODB_URI` (cada teste cria e apaga um banco `petcare_teste_*`, então o
usuário precisa poder criar bancos com esse nome: um MongoDB local serve; no Atlas, o
usuário restrito ao banco `petcare` não serve).

Roteiro de sistema no navegador (CT00–CT12, requer Node.js e Playwright), com o
sistema rodando e dados recém-recriados:

```bash
node tests/e2e/roteiro_sistema.js
```

## 9. Fora de escopo e decisões de projeto

**Fora de escopo:** pagamento online (o sistema só registra Dinheiro, Cartão ou PIX,
pagos na entrega), rastreamento GPS do veículo, folha de pagamento e envio de e-mail
(as notificações ficam na central do site; o e-mail por SMTP é evolução futura).

**Decisões:**
- O cadastro público cria apenas clientes; a conta da equipe vem do seed.
- Pet, serviço, van ou baia já usados em agendamentos não podem ser excluídos;
  vans, baias e bairros podem ser desativados.
- Datas e horas são gravadas como horário local de Itajubá (sem fuso); o Atlas as
  exibe com o sufixo `Z`, mas o valor é o horário local.
- O usuário de banco do projeto no Atlas tem só o papel `readWrite` no banco
  `petcare`. Por isso `python seed.py --resetar` apaga as coleções uma a uma, o que
  esse papel permite, em vez de apagar o banco inteiro.
- Ao renomear um bairro na Gestão, os agendamentos ainda em andamento passam a usar o
  novo nome; os concluídos e cancelados guardam o nome da época.
- A chave de sessão padrão serve apenas para execução local; ao publicar o sistema,
  defina `SECRET_KEY` no `.env`.
