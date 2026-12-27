/**
 * Slug de traduction d'une page du catalogue.
 * La page lit locales/articles/{data-pn-article-slug}.json.
 * Les pages de nation (nation-i18n) ne sont pas des articles à traduire ici.
 */
import fs from 'fs';
import path from 'path';

export function articleTranslationSlug(root, file) {
  const fp = path.join(root, file);
  if (!fs.existsSync(fp)) return null;
  const html = fs.readFileSync(fp, 'utf8');
  if (!html.includes('article-i18n.js') || !html.includes('pn-article-root')) {
    return null;
  }
  const match = html.match(/data-pn-article-slug=["']([^"']+)["']/);
  const slug = (match ? match[1] : file.replace(/\.html$/i, '')).trim();
  if (!slug || slug.includes('..')) return null;
  return slug;
}
