#!/usr/bin/env node
/**
 * guard-netsuite-deploy.js — hook PreToolUse (Bash | PowerShell).
 *
 * Intercepta `suitecloud file:upload` e `suitecloud project:deploy` e decide pela
 * conta-alvo (defaultAuthId do project.json do cliente) e pelo status do cliente:
 *
 *   conta sandbox (domínio -sbN no manageauth)          → segue normal
 *   conta produção + package.json "dome": { "live": false } → pede confirmação (ask)
 *   conta produção + cliente live ou não declarado       → bloqueia (deny)
 *
 * O tipo da conta vem do próprio CLI (`suitecloud account:manageauth --list`):
 * sandbox aparece com o domínio `<conta>-sbN.app.netsuite.com`; produção, sem
 * domínio. Não depende do nome do authid.
 *
 * Falhas do próprio hook (JSON inválido, CLI indisponível) não bloqueiam comandos
 * que não são deploy; num deploy, a dúvida vira bloqueio (fail-safe).
 */
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const DEPLOY_RE = /\bsuitecloud(?:\.cmd)?\b[\s\S]*?\b(file:upload|project:deploy)\b/i;
const STATUS_FILE = 'package.json';
const STATUS_KEY = 'dome.live';

function readStdin() {
    try { return fs.readFileSync(0, 'utf8'); } catch (e) { return ''; }
}

function respond(decision, reason) {
    process.stdout.write(JSON.stringify({
        hookSpecificOutput: {
            hookEventName: 'PreToolUse',
            permissionDecision: decision,
            permissionDecisionReason: reason,
        },
    }));
    process.exit(0);
}

/** Converte caminho do Git Bash (/c/Users/...) para Windows (C:/Users/...). */
function normalizePath(p) {
    const m = /^\/([a-zA-Z])\/(.*)$/.exec(p);
    return m ? `${m[1].toUpperCase()}:/${m[2]}` : p;
}

/** Diretório onde o comando roda: último `cd`/`Set-Location` do comando, senão o cwd. */
function resolveWorkDir(command, cwd) {
    const re = /(?:^|[;&|\n]\s*|\s)(?:cd|Set-Location|sl|pushd)\s+(?:-Path\s+)?(?:"([^"]+)"|'([^']+)'|([^\s;&|]+))/gi;
    let dir = cwd;
    let m;
    while ((m = re.exec(command)) !== null) {
        const target = normalizePath(m[1] || m[2] || m[3]);
        dir = path.isAbsolute(target) ? target : path.resolve(dir, target);
    }
    return dir;
}

/** Sobe a partir de `dir` até achar o project.json do SuiteCloud. */
function findProjectRoot(dir) {
    let current = path.resolve(dir);
    for (;;) {
        if (fs.existsSync(path.join(current, 'project.json'))) return current;
        const parent = path.dirname(current);
        if (parent === current) return null;
        current = parent;
    }
}

function main() {
    let input;
    try { input = JSON.parse(readStdin() || '{}'); } catch (e) { process.exit(0); }

    const command = (input.tool_input && input.tool_input.command) || '';
    const match = DEPLOY_RE.exec(command);
    if (!match) process.exit(0);
    const action = match[1].toLowerCase();

    const workDir = resolveWorkDir(command, input.cwd || process.cwd());
    const root = findProjectRoot(workDir);
    if (!root) process.exit(0); // sem projeto SDF: o próprio CLI vai recusar

    let authId;
    try {
        authId = JSON.parse(fs.readFileSync(path.join(root, 'project.json'), 'utf8')).defaultAuthId;
    } catch (e) {
        respond('deny', `Deploy bloqueado: não consegui ler o defaultAuthId de ${path.join(root, 'project.json')}.`);
    }
    if (!authId) respond('deny', `Deploy bloqueado: ${path.join(root, 'project.json')} sem defaultAuthId.`);

    let authList;
    try {
        authList = execSync('suitecloud account:manageauth --list', {
            cwd: root, encoding: 'utf8', timeout: 60000, stdio: ['ignore', 'pipe', 'pipe'], shell: true,
        });
    } catch (e) {
        respond('deny', `Deploy bloqueado: não consegui listar os authids (suitecloud account:manageauth --list) para saber se "${authId}" é sandbox ou produção.`);
    }

    const line = authList.split(/\r?\n/)
        .map((l) => l.replace(/\u001b\[[0-9;]*[A-Za-z]/g, '').trim())
        .find((l) => l.split('|')[0].trim() === authId);
    if (!line) respond('deny', `Deploy bloqueado: authid "${authId}" (project.json) não está configurado no SuiteCloud CLI.`);

    if (/-sb\d*\.app\.netsuite\.com/i.test(line)) process.exit(0); // sandbox: segue normal

    // Produção: depende do status declarado do cliente.
    const statusPath = path.join(root, STATUS_FILE);
    let live = null;
    if (fs.existsSync(statusPath)) {
        try {
            const dome = JSON.parse(fs.readFileSync(statusPath, 'utf8')).dome;
            live = dome && typeof dome.live === 'boolean' ? dome.live : null;
        } catch (e) { live = null; }
    }

    if (live === false) {
        respond('ask', `${action} em PRODUÇÃO (authid ${authId}). Cliente declarado como NÃO live (${STATUS_KEY} = false no ${STATUS_FILE}) — produção funciona como ambiente de desenvolvimento. Confirme este deploy.`);
    }

    const why = live === true
        ? `o cliente está declarado como LIVE (${STATUS_KEY} = true no ${STATUS_FILE})`
        : `o cliente não tem ${STATUS_KEY} declarado no ${STATUS_FILE} (sem declaração = tratado como live)`;
    respond('deny', `Deploy em PRODUÇÃO bloqueado (authid ${authId}): ${why}. `
        + 'Arquivos para produção de cliente live vão pelo PR para a main (skill deploy-prod) ou, se não houver CI/CD, '
        + 'pelo deploy manual executado pelo próprio usuário. Se o cliente ainda não está live, declare '
        + `"dome": { "live": false } no ${STATUS_FILE} da raiz do repositório do cliente. `
        + 'Para desenvolvimento, aponte o defaultAuthId do project.json para um sandbox.');
}

main();
