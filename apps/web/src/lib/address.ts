// G addresses encode a version byte, 32 public bytes and CRC-16/XMODEM (little endian).
// This is immediate form feedback. The service validates again with the Stellar SDK.
export function validAddress(text: string) {
  if (!/^G[A-Z2-7]{55}$/.test(text)) return false;
  let data = 0n;
  for (const character of text)
    data = (data << 5n) | BigInt("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567".indexOf(character));
  if (data >> 272n !== 48n) return false;
  let crc = 0;
  for (let byte = 34; byte >= 2; byte--) {
    crc ^= Number((data >> BigInt(byte * 8)) & 255n) << 8;
    for (let bit = 0; bit < 8; bit++) crc = ((crc << 1) ^ (crc & 0x8000 ? 0x1021 : 0)) & 0xffff;
  }
  return ((crc >> 8) | ((crc & 255) << 8)) === Number(data & 65535n);
}
