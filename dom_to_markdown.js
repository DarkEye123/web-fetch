// dom_to_markdown.js
// Runs in-page via page.evaluate() to convert DOM to LLM-friendly Markdown-like text.

(function () {
  // Remove script/style etc
  document.querySelectorAll(
    'script, style, noscript, meta, link, head, .cookie-banner, .cookie-consent, .gdpr-banner'
  ).forEach(el => el && el.remove && el.remove());

  // Remove typical site nav, footer, header
  const skipSelectors = [
    'nav',
    'header',
    'footer',
    '.top-nav',
    '.main-nav',
    '.site-header',
    '.site-footer',
    '.global-nav',
    '.breadcrumb',
    '.breadcrumbs',
    '.cookie-bar',
    '.cf-challenge',
    '.challenge-running',
    '#sidebar',
    '#left-sidebar'
  ];
  document.querySelectorAll(skipSelectors.join(', ')).forEach(el => el && el.remove && el.remove());

  // Choose content root
  const root =
    document.querySelector('main, article, .article-body, #content, .content') ||
    document.body;

  // Count repeated short button/link texts to detect noise
  const textCounts = {};
  root.querySelectorAll('button, a.btn, .btn, [role="button"]').forEach(el => {
    const t = (el.innerText || '').trim().toLowerCase();
    if (t.length > 0 && t.length < 40) {
      textCounts[t] = (textCounts[t] || 0) + 1;
    }
  });
  const repeatThreshold = 3;

  // Common UI noise phrases (CZ + EN)
  const noisePatterns = [
    'do košíku', 'přidat', 'košík', 'sledovat cenu', 'mega slevy',
    'super cena', 'registr', 'ihned k odběru', 'benefit',
    'přidat k oblíbeným', 'návrat na seznam', 'doprava zdarma při nákupu',
    'buy now', 'add to cart', 'related products', 'recommended'
  ];

  function isNoiseButton(el) {
    const tag = (el.tagName || '').toUpperCase();
    if (!['BUTTON', 'A'].includes(tag)) return false;
    const t = (el.innerText || '').trim().toLowerCase();
    if (!t || t.length > 50) return false;
    if (textCounts[t] && textCounts[t] >= repeatThreshold) return true;
    for (const p of noisePatterns) {
      if (t.includes(p)) return true;
    }
    return false;
  }

  function cleanWS(s) {
    return (s || '').replace(/\s+/g, ' ').trim();
  }

  function esc(s) {
    return (s || '')
      .replace(/\\/g, '\\\\')
      .replace(/`/g, '\\`')
      .replace(/\[/g, '\\[')
      .replace(/\]/g, '\\]');
  }

  // Detect if element is related-products / recommendations area
  function isRelatedSection(el) {
    const cls = (el.className || '').toString().toLowerCase();
    const txt = cleanWS((el.textContent || '').slice(0, 500)).toLowerCase();
    const keywords = [
      'příbuzné produkty', 'related products', 'recommended', 'you may also',
      'doporučujeme', 'možná vás zajímá', 'související produkty'
    ];
    return keywords.some(k => txt.includes(k) || cls.includes(k.replace(/\s+/g, '')));
  }

  // Summarize related products concisely
  function extractRelatedProducts(section) {
    const items = [];
    const links = Array.from(section.querySelectorAll('a'));
    for (const a of links) {
      const t = cleanWS(a.textContent || '');
      const href = (a.getAttribute('href') || '').trim();
      if (!t || t.length > 120) continue;
      // Skip pure UI noise
      if (isNoiseButton(a)) continue;
      if (items.length >= 10) break; // limit
      items.push({ text: t, href });
    }
    if (items.length === 0) return '';
    const lines = items.map(i =>
      `- [${esc(i.text)}](${esc(i.href)})`
    ).join('\n');
    return '\n\n## Related products\n\n' + lines + '\n';
  }

  function toMd(node, depth, maxDepth) {
    if (!node || !node.childNodes || depth > maxDepth) return '';
    const parts = [];

    for (const child of node.childNodes) {
      // Text nodes
      if (child.nodeType === 3) {
        const t = cleanWS(child.textContent || '');
        if (t) parts.push(esc(t));
        continue;
      }

      if (child.nodeType !== 1) continue;
      const tag = (child.tagName || '').toUpperCase();

      // Skip script/style etc
      if (['SCRIPT', 'STYLE', 'NOSCRIPT', 'META', 'LINK'].includes(tag)) continue;

      // Headings
      if (/^H[1-6]$/.test(tag)) {
        const level = parseInt(tag[1], 10);
        const t = cleanWS(child.textContent || '');
        if (t) {
          parts.push('\n\n' + '#'.repeat(Math.min(level + 1, 4)) + ' ' + esc(t) + '\n\n');
        }
        continue;
      }

      // Paragraph
      if (tag === 'P') {
        const t = cleanWS(child.textContent || '');
        if (t) {
          parts.push('\n\n' + esc(t) + '\n\n');
        }
        continue;
      }

      // List items at top level of UL/OL
      if (tag === 'UL' || tag === 'OL') {
        const items = child.querySelectorAll ? child.querySelectorAll(':scope > li') : [];
        const listParts = [];
        for (const li of items) {
          const t = cleanWS(li.textContent || '');
          if (t) listParts.push('- ' + esc(t));
        }
        if (listParts.length > 0) {
          parts.push('\n\n' + listParts.join('\n') + '\n\n');
        }
        continue;
      }

      // Table
      if (tag === 'TABLE') {
        const rows = child.querySelectorAll ? child.querySelectorAll('tr') : [];
        const lines = [];
        for (const row of rows) {
          const cells = row.querySelectorAll ? row.querySelectorAll('th, td') : [];
          const vals = [];
          for (const c of cells) {
            vals.push(cleanWS(c.textContent || '').replace(/\n/g, ' '));
          }
          if (vals.some(v => v.length > 0)) {
            lines.push('| ' + vals.join(' | ') + ' |');
          }
        }
        if (lines.length > 0) {
          parts.push(lines.join('\n') + '\n\n');
        }
        continue;
      }

      // Link
      if (tag === 'A') {
        const href = (child.getAttribute('href') || '').trim();
        const t = cleanWS(child.textContent || '');
        if (t && href) {
          parts.push('[' + esc(t) + '](' + esc(href) + ')');
        } else if (t) {
          parts.push(esc(t));
        }
        continue;
      }

      // Image
      if (tag === 'IMG') {
        const alt = (child.getAttribute('alt') || '').trim();
        if (alt) {
          parts.push('![' + esc(alt) + ']');
        }
        continue;
      }

      // Buttons: include only if not noise
      if (tag === 'BUTTON' || (tag === 'A' && child.getAttribute && (child.getAttribute('role') || '').toLowerCase() === 'button')) {
        if (isNoiseButton(child)) continue;
        const t = cleanWS(child.textContent || '');
        if (t) parts.push(esc(t));
        continue;
      }

      // Block-level: wrap with newlines
      if (['DIV', 'SECTION', 'MAIN', 'ARTICLE', 'ASIDE', 'BLOCKQUOTE'].includes(tag)) {
        if (isRelatedSection(child)) {
          const relMd = extractRelatedProducts(child);
          if (relMd.trim()) {
            parts.push(relMd);
          }
        } else {
          const inner = toMd(child, depth + 1, maxDepth);
          if (inner.trim()) {
            parts.push('\n' + inner + '\n');
          }
        }
        continue;
      }

      // Inline: just content
      if (['SPAN', 'STRONG', 'B', 'EM', 'I', 'U', 'SMALL', 'LABEL'].includes(tag)) {
        const t = cleanWS(child.textContent || '');
        if (t) parts.push(esc(t));
        continue;
      }

      // Fallback recursion
      const inner2 = toMd(child, depth + 1, maxDepth);
      if (inner2.trim()) {
        parts.push(inner2);
      }
    }

    return parts.join('');
  }

  const md = toMd(root, 0, 10);
  const normalized = (md || '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();

  return normalized || (root.innerText || '').trim();
})();
