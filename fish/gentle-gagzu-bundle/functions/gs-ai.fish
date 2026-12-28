function gs-ai --description 'Run the bundled Gentle AI binary from Gentle Shell'
    if not command -q node
        printf '%s\n' 'gs-ai: Node.js is required to launch the bundled Gentle AI binary.' >&2
        return 127
    end

    set -l prefix "$HOME/.gentle-shell"
    set -l script '
import { accessSync, constants, statSync } from "node:fs";
import { isAbsolute, join } from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";

const prefix = process.argv[1];
const userArgs = process.argv.slice(2);
const fail = (message) => {
    process.stderr.write("gs-ai: " + message + "\n");
    process.exit(1);
};

if (typeof prefix !== "string" || prefix.length === 0 || !isAbsolute(prefix)) {
    fail("the bundled Gentle Shell prefix is invalid: " + String(prefix));
}

const modulePath = join(prefix, "current", "node_modules", "gentle-pi", "runtime", "gentle-ai-binary.mjs");
try {
    if (!statSync(modulePath).isFile()) {
        fail("bundled Gentle AI module is missing: " + modulePath);
    }
} catch {
    fail("bundled Gentle AI module is missing: " + modulePath);
}

let api;
try {
    api = await import(pathToFileURL(modulePath).href);
} catch (error) {
    fail("unable to load bundled Gentle AI module: " + modulePath + " (" + (error && error.message ? error.message : String(error)) + ")");
}

if (typeof api.gentleAiBinaryPath !== "function" || typeof api.gentleAiIsolationEnv !== "function") {
    fail("bundled Gentle AI module is incompatible: gentleAiBinaryPath and gentleAiIsolationEnv exports must be callable.");
}

let binaryPath;
try {
    binaryPath = api.gentleAiBinaryPath();
} catch (error) {
    fail("unable to resolve bundled Gentle AI binary: " + (error && error.message ? error.message : String(error)));
}
if (typeof binaryPath !== "string" || binaryPath.length === 0 || !isAbsolute(binaryPath)) {
    fail("bundled Gentle AI module returned an invalid binary path.");
}
try {
    if (!statSync(binaryPath).isFile()) {
        fail("bundled Gentle AI binary is missing: " + binaryPath);
    }
    accessSync(binaryPath, constants.X_OK);
} catch {
    fail("bundled Gentle AI binary is missing or not executable: " + binaryPath);
}

let isolated;
try {
    isolated = api.gentleAiIsolationEnv({ ...process.env, GENTLE_SHELL_PREFIX: prefix });
} catch (error) {
    fail("unable to build bundled Gentle AI isolation environment: " + (error && error.message ? error.message : String(error)));
}
if (!isolated || typeof isolated !== "object"
    || isolated.GENTLE_SHELL_PREFIX !== prefix
    || isolated.GENTLE_AI_NO_SELF_UPDATE !== "1"
    || typeof isolated.GENTLE_AI_ENGRAM_BIN !== "string"
    || isolated.GENTLE_AI_ENGRAM_BIN.length === 0
    || !isAbsolute(isolated.GENTLE_AI_ENGRAM_BIN)) {
    fail("incompatible bundled Gentle AI isolation layout for prefix: " + prefix);
}

const result = spawnSync(binaryPath, userArgs, { env: isolated, stdio: "inherit" });
if (result.error) {
    fail("unable to launch bundled Gentle AI binary: " + result.error.message);
}
if (result.signal) {
    process.kill(process.pid, result.signal);
}
if (typeof result.status === "number") {
    process.exit(result.status);
}
process.exit(1);
'
    command node --input-type=module -e "$script" -- "$prefix" $argv
end
