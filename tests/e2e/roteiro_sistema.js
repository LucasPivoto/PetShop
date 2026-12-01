// Roteiro de testes de sistema (CT00–CT12) executado num navegador real.
//
// Pré-requisitos: Node.js e Playwright (npm i -D playwright && npx playwright install chromium),
// e o sistema rodando com dados de demonstração recém-criados:
//     python seed.py --resetar
//     python app.py
//     node tests/e2e/roteiro_sistema.js
//
// Variáveis opcionais: BASE_URL (padrão http://127.0.0.1:5000), PRINTS_DIR (pasta dos
// prints; padrão docs/img) e TAILWIND_CSS (CSS já compilado, para máquinas sem acesso ao
// CDN do Tailwind). Grava o resultado de cada verificação em e2e_resultados.json.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const RAIZ = path.resolve(__dirname, '..', '..');
const SP = process.env.RESULTADOS_DIR || __dirname;
const IMG = process.env.PRINTS_DIR || path.join(RAIZ, 'docs', 'img');
const css = process.env.TAILWIND_CSS ? fs.readFileSync(process.env.TAILWIND_CSS, 'utf8') : null;
const BASE = process.env.BASE_URL || 'http://127.0.0.1:5000';
fs.mkdirSync(IMG, { recursive: true });

const resultados = {};
const problemas = [];
let ctAtual = null;
function ct(id) { ctAtual = id; resultados[id] = resultados[id] || []; console.log('\n== ' + id); }
function ok(cond, msg) {
  console.log((cond ? 'OK    ' : 'FALHA ') + msg);
  resultados[ctAtual].push({ ok: !!cond, msg });
  if (!cond) problemas.push(ctAtual + ': ' + msg);
}

async function novaPagina(browser, opts) {
  const ctx = await browser.newContext({ deviceScaleFactor: 2, locale: 'pt-BR', ...opts });
  if (css) {  // sem acesso ao CDN: entrega o mesmo Tailwind v3 já compilado
    await ctx.route('https://cdn.tailwindcss.com/**', r => r.fulfill({
      contentType: 'application/javascript',
      body: 'window.tailwind={};var s=document.createElement("style");s.textContent=' +
        JSON.stringify(css) + ';document.head.appendChild(s);' }));
  }
  const page = await ctx.newPage();
  page.on('console', m => { if (m.type() === 'error') problemas.push('console: ' + m.text()); });
  page.on('pageerror', e => problemas.push('pageerror: ' + e.message));
  page.on('response', r => { if (r.status() >= 500) problemas.push('HTTP ' + r.status() + ' ' + r.url()); });
  page.on('dialog', d => d.accept());
  return page;
}
async function semToasts(page) {
  await page.evaluate(() => document.querySelectorAll('[data-toast]').forEach(t => t.remove()));
}
async function print(page, nome, opts = {}) {
  await page.waitForTimeout(450);
  if (!opts.manterToasts) await semToasts(page);
  await page.screenshot({ path: `${IMG}/${nome}.png`, fullPage: !!opts.full, clip: opts.clip });
}
async function login(page, email) {
  await page.goto(BASE + '/login');
  await page.fill('#email', email);
  await page.fill('#senha', '123456');
  await Promise.all([page.waitForNavigation(), page.click('form button.btn-primario')]);
}
async function sair(page) {
  const menu = page.locator('[data-alternar-menu]');
  if (await menu.isVisible()) await menu.click();
  await Promise.all([page.waitForNavigation(), page.click('form[action="/logout"] button')]);
}
async function slotsCarregados(page, tipo) {
  await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/horarios') && r.url().includes(tipo)),
    page.check(`input[name="tipo"][value="${tipo}"]`)]);
  await page.waitForTimeout(250);
}
const texto = (page, sel) => page.textContent(sel).then(t => (t || '').trim());
const amanha = () => { const d = new Date(); d.setDate(d.getDate() + 1); return d.toISOString().slice(0, 10); };

(async () => {
  const browser = await chromium.launch({ args: ['--lang=pt-BR'] });
  const page = await novaPagina(browser, { viewport: { width: 1280, height: 860 } });

  // ---------------------------------------------------------------- área pública
  ct('CT00');
  await page.goto(BASE + '/');
  ok((await page.locator('text=Cruzeiro').count()) === 0, 'home lista só bairros ativos (Cruzeiro inativo não aparece)');
  ok((await page.locator('article h3').count()) === 5, 'catálogo mostra os 5 serviços do banco');
  await print(page, 'fig06_home', { clip: { x: 0, y: 0, width: 1280, height: 1130 } });
  await page.goto(BASE + '/agendar');
  ok(page.url().includes('/login'), 'visitante que clica em Agendar é levado ao login');

  // ---------------------------------------------------------------- CT06 autenticação
  ct('CT06');
  await page.fill('#email', 'cliente@teste.com');
  await page.fill('#senha', 'senha-errada');
  await Promise.all([page.waitForNavigation(), page.click('form button.btn-primario')]);
  ok(await page.locator('text=E-mail ou senha inválidos').count() > 0, 'senha errada é recusada com mensagem');
  await page.goto(BASE + '/login');
  await print(page, 'fig07_login', { clip: { x: 0, y: 0, width: 1280, height: 640 } });
  const cad = await page.request.get(BASE + '/cadastro');
  const token = (await cad.text()).match(/name="_csrf" value="([^"]+)"/)[1];
  const dup = await page.request.post(BASE + '/cadastro', { form: {
    _csrf: token, nome: 'Outra', email: 'CLIENTE@teste.com', senha: '123456' } });
  ok(dup.status() === 409, 'cadastro com e-mail já existente responde 409 (Conflict)');

  // ---------------------------------------------------------------- CT07 perfil + pets
  ct('CT07');
  await login(page, 'cliente@teste.com');
  ok(page.url().endsWith('/meus-agendamentos'), 'cliente autenticado cai em Meus Agendamentos');
  await page.goto(BASE + '/perfil');
  await page.fill('#telefone', '(35) 98888-1234');
  await Promise.all([page.waitForNavigation(), page.click('form button.btn-primario')]);
  ok((await page.inputValue('#telefone')) === '(35) 98888-1234', 'perfil editado e salvo');
  await page.goto(BASE + '/pets/novo');
  await page.fill('#nome', 'Pipoca');
  await page.click('text=Gato');
  await page.selectOption('#porte', 'Pequeno');
  await page.fill('#restricoes_medicas', 'Estressa com secador');
  await Promise.all([page.waitForNavigation(), page.click('form button.btn-primario')]);
  ok((await page.locator('article:has-text("Pipoca")').count()) === 1, 'pet cadastrado aparece em Meus Pets');
  await page.click('article:has-text("Pipoca") >> text=Editar');
  await page.selectOption('#porte', 'Medio');
  await Promise.all([page.waitForNavigation(), page.click('form button.btn-primario')]);
  ok((await page.locator('article:has-text("Pipoca") >> text=Porte Médio').count()) === 1, 'pet editado (porte Médio)');
  await page.click('article:has-text("Pipoca") >> button:has-text("Excluir")');
  await page.waitForLoadState();
  ok((await page.locator('article:has-text("Pipoca")').count()) === 0, 'pet sem agendamentos excluído');
  await page.click('article:has-text("Thor") >> button:has-text("Excluir")');
  await page.waitForLoadState();
  ok((await page.locator('article:has-text("Thor")').count()) === 1, 'pet com agendamentos não pode ser excluído');
  await print(page, 'fig08_pets', { clip: { x: 0, y: 0, width: 1280, height: 620 } });

  // ---------------------------------------------------------------- CT08 preço por porte
  ct('CT08');
  await page.goto(BASE + '/agendar');
  await page.selectOption('#pet_id', { label: 'Thor (Cão)' });
  await page.check('input[name="servicos"][value="1"]');
  await page.check('input[name="servicos"][value="4"]');
  ok((await texto(page, '#resumo-total')) === 'R$ 105,00', 'Thor (Grande): Banho + Unhas = R$ 105,00 em tempo real');
  await page.selectOption('#pet_id', { label: 'Bob (Cão)' });
  ok((await texto(page, '#resumo-total')) === 'R$ 87,50', 'Bob (Médio): mesmo combo = R$ 87,50');

  // ---------------------------------------------------------------- CT01 campos obrigatórios
  ct('CT01');
  await page.goto(BASE + '/agendar');
  ok(await page.isDisabled('#btn-confirmar'), 'sem serviço e horário o botão Confirmar fica bloqueado');
  ok((await texto(page, '#resumo-pendencia')).includes('serviço'), 'a tela explica o que falta (serviço)');
  const ag0 = await page.request.get(BASE + '/agendar');
  const tok0 = (await ag0.text()).match(/name="_csrf" value="([^"]+)"/)[1];
  const vazio = await page.request.post(BASE + '/agendar', { form: { _csrf: tok0, pet_id: '1', tipo: 'PRESENCIAL_LOJA',
    data: amanha(), hora: '10:00', forma_pagamento: 'PIX' } });
  ok(vazio.status() === 400, 'envio forçado sem serviço é recusado pelo servidor (400)');

  // ---------------------------------------------------------------- CT03 bairro fora da cobertura
  ct('CT03');
  await page.goto(BASE + '/agendar');
  await page.selectOption('#pet_id', { label: 'Thor (Cão)' });
  await page.check('input[name="servicos"][value="1"]');
  await page.check('input[name="servicos"][value="4"]');
  await slotsCarregados(page, 'DOMICILIO_MOVEL');
  await page.selectOption('#bairro', 'Cruzeiro');
  ok(await page.isVisible('#alerta-bairro'), 'alerta de bairro fora da cobertura exibido');
  ok((await texto(page, '#alerta-bairro')).includes('loja física'), 'alerta sugere a loja física');
  ok(await page.isDisabled('#btn-confirmar'), 'confirmação bloqueada para Cruzeiro');
  await print(page, 'fig10_bairro_bloqueado', { clip: { x: 0, y: 700, width: 1280, height: 470 }, full: true });
  const forcado = await page.request.post(BASE + '/agendar', { form: { _csrf: tok0, pet_id: '1', servicos: '1',
    tipo: 'DOMICILIO_MOVEL', data: amanha(), hora: '11:00', bairro: 'Cruzeiro', endereco: 'Rua X, 1',
    forma_pagamento: 'PIX' } });
  ok(forcado.status() === 400, 'envio forçado com Cruzeiro é recusado pelo servidor (400)');

  // ---------------------------------------------------------------- CT02 + CT05 agendamento e conflito
  ct('CT02');
  await page.selectOption('#bairro', 'BPS');
  ok(!(await page.isVisible('#alerta-bairro')), 'com BPS o alerta some');
  await page.fill('#data', amanha());
  await page.dispatchEvent('#data', 'change');
  await page.waitForResponse(r => r.url().includes('/api/horarios'));
  await page.waitForTimeout(300);
  await page.click('#slots button[data-hora="10:00"]');
  await page.check('input[name="forma_pagamento"][value="PIX"]', { force: true });
  await page.waitForTimeout(500);
  await print(page, 'fig09_agendar', { full: true });
  await Promise.all([page.waitForNavigation(), page.click('#btn-confirmar')]);
  ok(page.url().endsWith('/meus-agendamentos'), 'agendamento em domicílio criado');
  ok((await page.locator('[data-painel="ativos"] article:has-text("Pendente")').count()) >= 1, 'nasce com status Pendente');
  // presencial na loja, horário livre
  await page.goto(BASE + '/agendar');
  await page.selectOption('#pet_id', { label: 'Bob (Cão)' });
  await page.check('input[name="servicos"][value="2"]');
  await page.fill('#data', amanha());
  await page.dispatchEvent('#data', 'change');
  await page.waitForResponse(r => r.url().includes('/api/horarios'));
  await page.waitForTimeout(300);
  await page.click('#slots button[data-hora="14:00"]');
  await page.check('input[name="forma_pagamento"][value="Cartao"]', { force: true });
  await Promise.all([page.waitForNavigation(), page.click('#btn-confirmar')]);
  ok(page.url().endsWith('/meus-agendamentos'), 'agendamento presencial (loja) em horário livre criado');

  ct('CT05');
  await sair(page);
  await login(page, 'maria@teste.com');
  await page.goto(BASE + '/agendar');
  await page.fill('#data', amanha());
  await page.dispatchEvent('#data', 'change');
  await slotsCarregados(page, 'DOMICILIO_MOVEL');
  ok(await page.isDisabled('#slots button[data-hora="10:00"]'), 'para outro cliente, 10:00 da van aparece ocupado');
  const tokM = (await (await page.request.get(BASE + '/agendar')).text()).match(/name="_csrf" value="([^"]+)"/)[1];
  const conflito = await page.request.post(BASE + '/agendar', { form: { _csrf: tokM, pet_id: '3', servicos: '1',
    tipo: 'DOMICILIO_MOVEL', data: amanha(), hora: '10:00', bairro: 'Centro', endereco: 'Praça Theodomiro Santiago, 45',
    forma_pagamento: 'PIX' } });
  ok(conflito.status() === 400 && (await conflito.text()).includes('disponível nesse horário'),
     'segundo agendamento no mesmo horário da van é recusado com mensagem');
  await sair(page);

  // ---------------------------------------------------------------- CT04 máquina de estados (prestador)
  ct('CT04');
  await login(page, 'admin@petmovel.com');
  ok(page.url().endsWith('/painel'), 'prestador cai no painel');
  await print(page, 'fig12_painel', { full: true });
  await page.goto(BASE + '/painel?data=' + amanha());
  const card = 'article:has-text("Rua Coronel Rennó")';
  ok((await page.locator(`${card} button:has-text("Concluir")`).count()) === 0, 'Pendente não oferece "Finalizar" (sem saltos)');
  for (const [acao, status] of [['confirmar', 'Confirmado'], ['iniciar_deslocamento', 'Em Deslocamento'],
                                ['iniciar_atendimento', 'Em Atendimento'], ['concluir', 'Concluído']]) {
    await Promise.all([page.waitForNavigation(), page.click(`${card} form:has(input[value="${acao}"]) button`)]);
    ok((await page.locator(`${card} >> text=${status}`).count()) >= 1, `transição ${acao} → ${status}`);
  }
  ok((await page.locator(`${card} >> text=Van PetMóvel 01`).count()) === 1, 'van alocada automaticamente na confirmação');
  // loja: Confirmado -> Em Atendimento direto
  const cardLoja = 'article:has-text("Tosa Higiênica"):has-text("14:00")';
  await Promise.all([page.waitForNavigation(), page.click(`${cardLoja} form:has(input[value="confirmar"]) button`)]);
  ok((await page.locator(`${cardLoja} form:has(input[value="iniciar_deslocamento"])`).count()) === 0,
     'na loja física não existe "Iniciar deslocamento"');
  ok((await page.locator(`${cardLoja} >> text=Baia 01`).count()) === 1, 'baia livre alocada na confirmação');
  await print(page, 'fig13_painel_estados', { full: true });
  // transição forjada
  const tokP = (await (await page.request.get(BASE + '/painel')).text()).match(/name="_csrf" value="([^"]+)"/)[1];
  const forj = await page.request.post(BASE + '/agendamentos/4/acao', { form: { _csrf: tokP, acao: 'concluir' } });
  const painelHoje = await (await page.request.get(BASE + '/painel')).text();
  const card4 = painelHoje.split('#4 ·')[1] || '';
  ok((await forj.text()).includes('não permitida') && card4.slice(0, 400).includes('Pendente'),
     'transição forjada Pendente → Concluído é recusada e o status continua Pendente');

  // ---------------------------------------------------------------- CT11 gestão
  ct('CT11');
  await page.goto(BASE + '/gestao?aba=bairros');
  await print(page, 'fig14_gestao', { clip: { x: 0, y: 0, width: 1280, height: 860 } });
  await Promise.all([page.waitForNavigation(),
    page.click('div.cartao:has(input[value="Cruzeiro"]) form[action$="/alternar"] button')]);
  await page.goto(BASE + '/');
  ok((await page.locator('text=Cruzeiro').count()) >= 1, 'ativar Cruzeiro na gestão o publica na home');
  await page.goto(BASE + '/gestao?aba=bairros');
  await Promise.all([page.waitForNavigation(),
    page.click('div.cartao:has(input[value="Cruzeiro"]) form[action$="/alternar"] button')]);

  // ---------------------------------------------------------------- CT09 controle de acesso
  ct('CT09');
  await sair(page);
  await login(page, 'cliente@teste.com');
  await page.goto(BASE + '/painel');
  ok(!page.url().includes('/painel'), 'cliente não acessa o painel do prestador');
  const alheio = await page.request.get(BASE + '/pets/3/editar');
  ok(alheio.status() === 404, 'pet de outro tutor responde 404');

  // ---------------------------------------------------------------- CT04 (visão do cliente) + notificações
  ct('CT04');
  await page.goto(BASE + '/meus-agendamentos');
  await page.click('[data-aba="historico"]');
  ok((await page.locator('[data-painel="historico"] article:has-text("Concluído")').count()) >= 2,
     'atendimento concluído aparece no histórico do cliente');
  await print(page, 'fig11_historico', { clip: { x: 0, y: 0, width: 1280, height: 860 } });
  await page.goto(BASE + '/notificacoes');
  ok((await page.locator('li:has-text("Status: Concluído")').count()) >= 1, 'notificação de conclusão registrada');
  await print(page, 'fig15_notificacoes', { clip: { x: 0, y: 0, width: 1280, height: 760 } });

  // ---------------------------------------------------------------- CT12 responsividade
  ct('CT12');
  const cel = await novaPagina(browser, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  for (const caminho of ['/', '/login']) {
    await cel.goto(BASE + caminho);
    const sobra = await cel.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    ok(sobra <= 0, `${caminho} sem rolagem horizontal em 390 px`);
  }
  await cel.goto(BASE + '/');
  await print(cel, 'fig16_celular', { clip: { x: 0, y: 0, width: 390, height: 844 } });
  await login(cel, 'admin@petmovel.com');
  const sobraP = await cel.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  ok(sobraP <= 0, '/painel sem rolagem horizontal em 390 px');

  await browser.close();
  fs.writeFileSync(SP + '/e2e_resultados.json', JSON.stringify({ resultados, problemas }, null, 1));
  const total = Object.values(resultados).flat();
  console.log(`\n${total.filter(r => r.ok).length}/${total.length} verificações aprovadas`);
  console.log(problemas.length ? 'PROBLEMAS:\n' + problemas.join('\n') : 'SEM PROBLEMAS');
})().catch(e => { console.error('ERRO', e); process.exit(1); });
