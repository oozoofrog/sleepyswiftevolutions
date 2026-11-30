export declare const DEFAULT_PROJECT_ROOT: string;

export interface EnvFileDeps {
  existsSync?: (filePath: string) => boolean;
  readFileSync?: (filePath: string, encoding: BufferEncoding) => string;
}

export interface FindKcSecretDeps {
  env?: NodeJS.ProcessEnv;
  isExecutable?: (filePath: string) => boolean;
  homedir?: string;
}

export interface ResolveEvoOptions extends EnvFileDeps, FindKcSecretDeps {
  projectRoot?: string;
  envFilePath?: string;
  tsxBin?: string;
  cliPath?: string;
  checkKcSecretStatus?: (kcSecretBin: string, keyName: string, env: NodeJS.ProcessEnv) => boolean;
}

export interface ResolvedEvoCommand {
  command: string;
  args: string[];
  usedKcSecret: boolean;
}

export declare function hasNonEmptyEnvFileKey(
  envFilePath: string,
  keyName?: string,
  deps?: EnvFileDeps,
): boolean;

export declare function findKcSecret(deps?: FindKcSecretDeps): string | null;

export declare function resolveEvoCommand(
  cliArgs: string[],
  options?: ResolveEvoOptions,
): ResolvedEvoCommand;

export declare function runEvo(cliArgs?: string[], options?: ResolveEvoOptions): void;
