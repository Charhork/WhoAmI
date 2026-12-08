import yauzl from 'yauzl';

export async function withZip(file, action) {
  const zip = await yauzl.openPromise(file, { lazyEntries: true, autoClose: false, strictFileNames: true, validateEntrySizes: true });
  try { return await action(zip); }
  finally { zip.close(); }
}

export async function readEntry(zip, entry, limit = 256 * 1024 * 1024) {
  if (entry.uncompressedSize > limit) throw new Error('压缩包内文件过大');
  const stream = await zip.openReadStreamPromise(entry);
  const chunks = []; let length = 0;
  for await (const chunk of stream) {
    length += chunk.length;
    if (length > limit) throw new Error('压缩包内文件过大');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks, length);
}

export function safeZipName(name) {
  return typeof name === 'string' && name.length > 0 && !name.includes('\\') && !name.includes(':') &&
    !name.startsWith('/') && !name.split('/').some(p => !p || p === '.' || p === '..');
}
