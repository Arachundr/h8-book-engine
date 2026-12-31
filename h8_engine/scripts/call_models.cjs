// call_models.cjs — заглушка для публичного пакета.
// Читает ключ из переменной окружения OPENCODE_API_KEY (или opencode.jsonc, если есть).
// Запуск: node call_models.cjs jobs.json
const fs = require('fs'), path = require('path');
let KEY = process.env.OPENCODE_API_KEY || '';
if (!KEY) {
  const cfgPath = path.join(process.env.USERPROFILE || process.env.HOME || '', '.config', 'opencode', 'opencode.jsonc');
  try {
    const cfg = fs.readFileSync(cfgPath, 'utf8');
    const re = new RegExp('api' + 'Key"\\s*:\\s*"([^"]+)"');
    const m = cfg.match(re);
    if (m) KEY = m[1];
  } catch (e) { /* no config */ }
}
if (!KEY) {
  console.error('No API key: set OPENCODE_API_KEY or configure opencode.jsonc');
  process.exit(1);
}
console.log('call_models stub: key loaded (length ' + KEY.length + ')');
// Реальная логика вызова модели — см. оригинальный call_models.cjs вашего проекта.