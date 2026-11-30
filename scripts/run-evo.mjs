import { spawn, spawnSync } from "node:child_process";
import { accessSync, constants as fsConstants, existsSync, readFileSync, realpathSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parse as parseDotenv } from "dotenv";

const SECRET_KEY = "GEMINI_API_KEY";
const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_PROJECT_ROOT = path.resolve(SCRIPT_DIR, "..");

function defaultIsExecutable(filePath) {
  try {
    accessSync(filePath, fsConstants.X_OK);
    return true;
  } catch {
    return false;
  }
}

/**
 * Checks whether a .env file defines a non-empty value for keyName without ever returning or logging the value.
 */
export function hasNonEmptyEnvFileKey(envFilePath, keyName = SECRET_KEY, deps = {}) {
  const fileExists = deps.existsSync ?? existsSync;
  const readFile = deps.readFileSync ?? readFileSync;

  if (!fileExists(envFilePath)) {
    return false;
  }

  try {
    const parsed = parseDotenv(readFile(envFilePath, "utf8"));
    const value = parsed[keyName];
    return typeof value === "string" && value.trim().length > 0;
  } catch {
    return false;
  }
}

/**
 * Locates the kc-secret binary in PATH or ~/.local/bin/kc-secret.
 */
export function findKcSecret(deps = {}) {
  const env = deps.env ?? process.env;
  const isExecutable = deps.isExecutable ?? defaultIsExecutable;
  const homedir = deps.homedir ?? os.homedir();

  const pathVar = env.PATH ?? "";
  for (const dir of pathVar.split(path.delimiter)) {
    if (!dir) continue;
    const candidate = path.join(dir, "kc-secret");
    if (isExecutable(candidate)) {
      return candidate;
    }
  }

  const fallback = path.join(homedir, ".local", "bin", "kc-secret");
  if (isExecutable(fallback)) {
    return fallback;
  }

  return null;
}

function defaultCheckKcSecretStatus(kcSecretBin, keyName, env) {
  const result = spawnSync(kcSecretBin, ["status", keyName], {
    stdio: "ignore",
    env,
  });
  return result.status === 0;
}

/**
 * Resolves the command and arguments to launch src/cli.ts, wrapping with kc-secret when appropriate.
 */
export function resolveEvoCommand(cliArgs, options = {}) {
  const env = options.env ?? process.env;
  const projectRoot = options.projectRoot ?? DEFAULT_PROJECT_ROOT;
  const envFilePath = options.envFilePath ?? path.join(projectRoot, ".env");
  const fileExists = options.existsSync ?? existsSync;
  const localTsx = path.join(projectRoot, "node_modules", ".bin", "tsx");
  const tsxBin = options.tsxBin ?? (fileExists(localTsx) ? localTsx : "tsx");
  const cliPath = options.cliPath ?? path.join(projectRoot, "src", "cli.ts");
  const baseArgs = [cliPath, ...cliArgs];

  const envHasKey = typeof env[SECRET_KEY] === "string" && env[SECRET_KEY].trim().length > 0;
  if (envHasKey || hasNonEmptyEnvFileKey(envFilePath, SECRET_KEY, options)) {
    return { command: tsxBin, args: baseArgs, usedKcSecret: false };
  }

  const kcSecretBin = findKcSecret(options);
  const checkStatus = options.checkKcSecretStatus ?? defaultCheckKcSecretStatus;
  if (kcSecretBin && checkStatus(kcSecretBin, SECRET_KEY, env)) {
    return {
      command: kcSecretBin,
      args: ["run", "-k", SECRET_KEY, "--", tsxBin, ...baseArgs],
      usedKcSecret: true,
    };
  }

  return { command: tsxBin, args: baseArgs, usedKcSecret: false };
}

export function runEvo(cliArgs = process.argv.slice(2), options = {}) {
  const env = options.env ?? process.env;
  const { command, args } = resolveEvoCommand(cliArgs, options);
  const child = spawn(command, args, {
    stdio: "inherit",
    env,
  });

  const forwardedSignals = ["SIGINT", "SIGTERM", "SIGHUP"];
  const handlers = new Map();

  for (const sig of forwardedSignals) {
    const handler = () => {
      if (!child.killed) {
        child.kill(sig);
      }
    };
    handlers.set(sig, handler);
    process.on(sig, handler);
  }

  const cleanup = () => {
    for (const [sig, handler] of handlers) {
      process.off(sig, handler);
    }
  };

  child.on("error", (err) => {
    cleanup();
    console.error(`Failed to start ${command}: ${err.message}`);
    process.exit(1);
  });

  child.on("exit", (code, signal) => {
    cleanup();
    if (signal) {
      process.kill(process.pid, signal);
      return;
    }
    process.exit(code ?? 1);
  });
}

function isMainModule() {
  if (!process.argv[1]) return false;
  try {
    return realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]);
  } catch {
    return import.meta.url === pathToFileURL(process.argv[1]).href;
  }
}

if (isMainModule()) {
  runEvo();
}
