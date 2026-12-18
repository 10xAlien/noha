// Device keys stay non-extractable. IndexedDB can structured-clone a CryptoKey.
export const aesKey = () =>
  crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);

export type Box = { iv: string; ciphertext: string };

function base64(data: Uint8Array) {
  let s = "";
  for (let i = 0; i < data.length; i += 8192)
    s += String.fromCharCode(...data.subarray(i, i + 8192));
  return btoa(s);
}

function bytes(s: string) {
  return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
}

export async function seal(key: CryptoKey, data: unknown, domain: string): Promise<Box> {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encoder = new TextEncoder();
  const plaintext = encoder.encode(JSON.stringify(data));
  try {
    const ciphertext = await crypto.subtle.encrypt(
      { name: "AES-GCM", iv, additionalData: encoder.encode(domain) },
      key,
      plaintext,
    );
    return { iv: base64(iv), ciphertext: base64(new Uint8Array(ciphertext)) };
  } finally {
    plaintext.fill(0);
  }
}

export async function open<T>(key: CryptoKey, box: Box, domain: string): Promise<T> {
  const iv = bytes(box.iv);
  if (iv.length !== 12) throw Error("Invalid vault nonce.");
  const plaintext = new Uint8Array(
    await crypto.subtle.decrypt(
      { name: "AES-GCM", iv, additionalData: new TextEncoder().encode(domain) },
      key,
      bytes(box.ciphertext),
    ),
  );
  try {
    return JSON.parse(new TextDecoder().decode(plaintext));
  } finally {
    plaintext.fill(0);
  }
}
