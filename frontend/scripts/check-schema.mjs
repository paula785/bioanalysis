import { readFile, unlink } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const temp = path.join(root, 'src/api/schema.check.d.ts');
const command = path.join(root, 'node_modules/openapi-typescript/bin/cli.js');
const result = spawnSync(process.execPath, [command, path.join(root, 'openapi.json'), '-o', temp], {
  encoding: 'utf8',
});
if (result.status !== 0) {
  process.stderr.write(result.stderr || result.stdout);
  process.exit(1);
}
try {
  const [actual, expected] = await Promise.all([
    readFile(temp, 'utf8'),
    readFile(path.join(root, 'src/api/schema.d.ts'), 'utf8'),
  ]);
  if (actual !== expected) {
    process.stderr.write('Generated API types drifted. Run npm run api:generate.\n');
    process.exitCode = 1;
  } else process.stdout.write('Generated API types are current.\n');
} finally {
  await unlink(temp);
}
