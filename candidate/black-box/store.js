import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

const FILE = resolve('candidate/black-box/handover.json');

export const BLACK_BOX_STATUS = {
  implemented: true,
  message: 'Persistent JSON handover store is ready.',
};

async function load() {
  try {
    return JSON.parse(await readFile(FILE, 'utf8'));
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return { entries: [] };
  }
}

export async function saveEntry(entry) {
  if (!entry || typeof entry !== 'object') {
    return { ok: false, message: 'Entry must be an object.' };
  }
  const data = await load();
  data.entries.push({ ...entry, savedAt: new Date().toISOString() });
  await mkdir(dirname(FILE), { recursive: true });
  await writeFile(FILE, JSON.stringify(data, null, 2));
  return { ok: true, entry };
}

export async function listEntries() {
  const data = await load();
  return { ok: true, entries: data.entries };
}

export async function queryEntries(query = {}) {
  const data = await load();
  const term = String(query.text || query.term || '').toLowerCase();
  const entries = data.entries.filter(entry =>
    JSON.stringify(entry).toLowerCase().includes(term)
  );
  return { ok: true, entries };
}

export async function exportHandover() {
  const data = await load();
  return { ok: true, summary: data };
}
