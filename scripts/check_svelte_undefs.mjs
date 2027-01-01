/**
 * Zero-dependency static undefined-identifier guard for Svelte 5 <script> blocks.
 * Uses `svelte/compiler` parse (modern AST) to catch bugs like a missing import
 * (e.g., `saveCustomWeights is not defined` inside `onMount`) at `pnpm run check` time.
 */

import fs from 'node:fs';
import path from 'node:path';
import { parse } from 'svelte/compiler';

const ROOT = path.resolve('src/components');
const GLOBALS = new Set([
  'console', 'window', 'document', 'navigator', 'localStorage', 'sessionStorage',
  'location', 'history', 'fetch', 'URL', 'URLSearchParams', 'Blob', 'FileReader',
  'FormData', 'Headers', 'Request', 'Response', 'AbortController', 'CustomEvent',
  'Event', 'HTMLElement', 'HTMLCanvasElement', 'Worker', 'TextEncoder', 'TextDecoder',
  'Uint8Array', 'ArrayBuffer', 'DataView', 'Map', 'Set', 'WeakMap', 'WeakSet',
  'Array', 'Object', 'String', 'Number', 'Boolean', 'Math', 'Date', 'JSON',
  'RegExp', 'Error', 'TypeError', 'RangeError', 'Promise', 'Symbol', 'BigInt',
  'Intl', 'Proxy', 'Reflect', 'parseInt', 'parseFloat', 'isNaN', 'isFinite',
  'encodeURIComponent', 'decodeURIComponent', 'encodeURI', 'decodeURI', 'btoa', 'atob',
  'setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'requestAnimationFrame',
  'cancelAnimationFrame', 'queueMicrotask', 'structuredClone', 'performance', 'crypto',
  'globalThis', 'undefined', 'NaN', 'Infinity', 'arguments', 'alert', 'confirm', 'prompt',
  'DOMParser', 'Image', 'XMLSerializer', 'MutationObserver', 'IntersectionObserver',
  'ResizeObserver', 'CSS', 'getComputedStyle', 'matchMedia',
  '$state', '$derived', '$effect', '$props', '$bindable', '$inspect', '$host',
]);

function walkSvelteFiles(dir) {
  const out = [];
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...walkSvelteFiles(full));
    else if (ent.name.endsWith('.svelte')) out.push(full);
  }
  return out;
}

function collectPatternNames(node, set) {
  if (!node || typeof node !== 'object') return;
  if (node.type === 'Identifier') { set.add(node.name); return; }
  if (node.type === 'AssignmentPattern') return collectPatternNames(node.left, set);
  if (node.type === 'RestElement') return collectPatternNames(node.argument, set);
  if (node.type === 'ArrayPattern') {
    for (const el of node.elements || []) collectPatternNames(el, set);
    return;
  }
  if (node.type === 'ObjectPattern') {
    for (const prop of node.properties || []) {
      if (prop.type === 'RestElement') collectPatternNames(prop.argument, set);
      else collectPatternNames(prop.value, set);
    }
  }
}

function collectTopLevelBindings(body) {
  const names = new Set();
  for (const stmt of body || []) {
    if (stmt.type === 'ImportDeclaration') {
      for (const sp of stmt.specifiers || []) {
        if (sp.local?.name) names.add(sp.local.name);
      }
    } else if (stmt.type === 'VariableDeclaration') {
      for (const d of stmt.declarations || []) collectPatternNames(d.id, names);
    } else if (stmt.type === 'FunctionDeclaration' || stmt.type === 'ClassDeclaration') {
      if (stmt.id?.name) names.add(stmt.id.name);
    } else if (stmt.type === 'ExportNamedDeclaration' && stmt.declaration) {
      for (const n of collectTopLevelBindings([stmt.declaration])) names.add(n);
    }
  }
  return names;
}

function checkNode(node, scopes, errors, file) {
  if (!node || typeof node !== 'object') return;
  if (Array.isArray(node)) {
    for (const item of node) checkNode(item, scopes, errors, file);
    return;
  }

  const isKnown = (name) => {
    if (GLOBALS.has(name) || name.startsWith('$')) return true;
    for (let i = scopes.length - 1; i >= 0; i--) {
      if (scopes[i].has(name)) return true;
    }
    return false;
  };

  if (
    node.type === 'FunctionDeclaration' ||
    node.type === 'FunctionExpression' ||
    node.type === 'ArrowFunctionExpression'
  ) {
    const inner = new Set();
    if (node.id?.name) inner.add(node.id.name);
    for (const p of node.params || []) collectPatternNames(p, inner);
    if (node.body?.type === 'BlockStatement') {
      for (const s of node.body.body || []) {
        if (s.type === 'VariableDeclaration') {
          for (const d of s.declarations || []) collectPatternNames(d.id, inner);
        } else if (s.type === 'FunctionDeclaration' && s.id?.name) {
          inner.add(s.id.name);
        }
      }
    }
    scopes.push(inner);
    checkNode(node.body, scopes, errors, file);
    scopes.pop();
    return;
  }

  if (node.type === 'BlockStatement') {
    const inner = new Set();
    for (const s of node.body || []) {
      if (s.type === 'VariableDeclaration') {
        for (const d of s.declarations || []) collectPatternNames(d.id, inner);
      } else if (s.type === 'FunctionDeclaration' && s.id?.name) {
        inner.add(s.id.name);
      } else if (s.type === 'ClassDeclaration' && s.id?.name) {
        inner.add(s.id.name);
      }
    }
    scopes.push(inner);
    checkNode(node.body, scopes, errors, file);
    scopes.pop();
    return;
  }

  if (node.type === 'ForStatement' || node.type === 'ForOfStatement' || node.type === 'ForInStatement') {
    const inner = new Set();
    const init = node.init || node.left;
    if (init?.type === 'VariableDeclaration') {
      for (const d of init.declarations || []) collectPatternNames(d.id, inner);
    }
    scopes.push(inner);
    checkNode(node.init, scopes, errors, file);
    checkNode(node.left, scopes, errors, file);
    checkNode(node.right, scopes, errors, file);
    checkNode(node.test, scopes, errors, file);
    checkNode(node.update, scopes, errors, file);
    checkNode(node.body, scopes, errors, file);
    scopes.pop();
    return;
  }

  if (node.type === 'CatchClause') {
    const inner = new Set();
    collectPatternNames(node.param, inner);
    scopes.push(inner);
    checkNode(node.body, scopes, errors, file);
    scopes.pop();
    return;
  }

  if (node.type === 'MemberExpression') {
    checkNode(node.object, scopes, errors, file);
    if (node.computed) checkNode(node.property, scopes, errors, file);
    return;
  }
  if (node.type === 'Property') {
    if (node.computed) checkNode(node.key, scopes, errors, file);
    checkNode(node.value, scopes, errors, file);
    return;
  }
  if (
    node.type === 'ImportDeclaration' ||
    node.type === 'MetaProperty' ||
    node.type === 'TSTypeAliasDeclaration' ||
    node.type === 'TSInterfaceDeclaration' ||
    node.type === 'TSTypeAnnotation' ||
    node.type === 'TSTypeReference' ||
    node.type === 'TSAsExpression'
  ) {
    if (node.type === 'TSAsExpression') checkNode(node.expression, scopes, errors, file);
    return;
  }
  if (node.type === 'Identifier') {
    if (!isKnown(node.name)) {
      const ln = node.loc?.start?.line ?? '?';
      errors.push(`${path.relative(process.cwd(), file)}:${ln}: undefined identifier \`${node.name}\``);
    }
    return;
  }
  if (node.type === 'LabeledStatement') {
    checkNode(node.body, scopes, errors, file);
    return;
  }
  if (node.type === 'VariableDeclarator') {
    checkNode(node.init, scopes, errors, file);
    return;
  }

  for (const [k, v] of Object.entries(node)) {
    if (
      k === 'loc' || k === 'start' || k === 'end' || k === 'type' ||
      k === 'typeAnnotation' || k === 'typeParameters' || k === 'typeArguments' || k === 'returnType'
    ) continue;
    if (k === 'id' && (node.type === 'FunctionDeclaration' || node.type === 'ClassDeclaration')) continue;
    if (k === 'key' && node.type === 'MethodDefinition' && !node.computed) continue;
    if (k === 'key' && node.type === 'Property' && !node.computed) continue;
    checkNode(v, scopes, errors, file);
  }
}

const errors = [];
const files = walkSvelteFiles(ROOT);
for (const file of files) {
  const src = fs.readFileSync(file, 'utf-8');
  let ast;
  try {
    ast = parse(src, { modern: true });
  } catch (err) {
    errors.push(`${path.relative(process.cwd(), file)}: parse error: ${err?.message || err}`);
    continue;
  }
  const top = new Set();
  if (ast.module?.content?.body) {
    for (const n of collectTopLevelBindings(ast.module.content.body)) top.add(n);
  }
  if (ast.instance?.content?.body) {
    for (const n of collectTopLevelBindings(ast.instance.content.body)) top.add(n);
    checkNode(ast.instance.content.body, [top], errors, file);
  }
}

if (errors.length > 0) {
  for (const e of errors) console.error(`[FAIL] ${e}`);
  process.exit(1);
}
console.log(`[OK] Svelte no-undef guard passed across ${files.length} components (0 undefined calls).`);
