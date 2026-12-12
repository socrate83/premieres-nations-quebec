#!/usr/bin/env node
/**
 * Vérifie qu'aucun hébergeur d'images / app externe interdit ne reste dans le site.
 * Interdit : hôtes *base44* (media ou app). Les images doivent être locales.
 */
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const bad = [];
const exts = new Set(['.html', '.js', '.mjs', '.json', '.jsx', '.md', '.css', '.mhtml']);
const forbid = /(?:media\.)?base44\.com|base44\.app/i;

function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === '.git' || entry.name === 'node_modules') continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full);
    else if (exts.has(path.extname(entry.name))) {
      if (path.basename(full) === 'repair-local-images.mjs') continue;
      const text = fs.readFileSync(full, 'utf8');
      if (forbid.test(text)) bad.push(path.relative(root, full));
    }
  }
}

walk(root);
if (bad.length) {
  console.error(`Hôte externe interdit encore présent dans ${bad.length} fichier(s) :`);
  for (const f of bad) console.error(' -', f);
  process.exit(1);
}
console.log('OK — aucune URL base44.com / base44.app dans le site.');
