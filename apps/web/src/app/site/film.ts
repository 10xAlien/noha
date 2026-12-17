export const duration = 120;
export const chapters = [
  { at: 0, name: "Faces can be faked" },
  { at: 18, name: "Keys can be broken" },
  { at: 36, name: "Your mind is the key" },
  { at: 62, name: "Present to pay" },
  { at: 88, name: "Try to break it" },
];

export const captions = [
  { at: 0, name: "[Soft electronic music] What if a wallet asked for a brain signal?" },
  { at: 4, name: "A photograph can be copied. Noha tries a different kind of key." },
  { at: 8, name: "Two first-day recordings seal a signing key on your device." },
  { at: 13, name: "In this replay, the owner returns a month later." },
  { at: 18, name: "A Stellar key pays the fee. Its Ed25519 signature is 64 bytes." },
  { at: 24, name: "Noha signs the payment with ML-DSA-44. Each signature is 2,420 bytes." },
  { at: 30, name: "The smart account verifies its own signature and spending rules." },
  { at: 36, name: "Four electrodes measure small changes in voltage." },
  { at: 42, name: "Noha compares patterns across eyes-open and eyes-closed recordings." },
  { at: 47, name: "The public replay uses EEG from a laboratory cap." },
  { at: 50, name: "Participant 46 enrolled with two sessions on the first day." },
  { at: 54, name: "Minute four of the later visit unlocks the same signer." },
  { at: 58, name: "Minute five signs a separate request." },
  { at: 62, name: "On Stellar testnet, a signed heartbeat opens a 90-second window." },
  { at: 67, name: "The signed transfer must fit within that window and the spending cap." },
  { at: 72, name: "This archived payment returned one test XLM to the fee payer." },
  { at: 76, name: "The ledger closed five seconds after the heartbeat." },
  { at: 80, name: "In a second test, the spending window expired." },
  { at: 84, name: "At 100 seconds, the account refused a signed payment." },
  { at: 88, name: "Attack Lab shows where each check happens." },
  { at: 92, name: "Participant 45 failed to unlock this example vault." },
  { at: 96, name: "The contract rejected a damaged signature." },
  { at: 100, name: "It also rejected the late payment." },
  { at: 104, name: "A separate model verified 56 of 75 owner attempts." },
  { at: 108, name: "Two attempts by other people also succeeded." },
  { at: 113, name: "Try the public recordings in the Neural Console." },
  { at: 117, name: "[Music fades]" },
];

const pad = (n: number) => String(Math.floor(n)).padStart(2, "0");
export const clock = (time: number) => `${Math.floor(time / 60)}:${pad(time % 60)}`;
export const chapterAt = (time: number) => chapters.findLastIndex(({ at }) => at <= time);

// The custom timeline and native media controls share the same cue boundaries.
function track(entries: typeof chapters) {
  const stamp = (t: number) => `00:${pad(t / 60)}:${pad(t % 60)}.000`;
  const cues = entries.map(
    ({ at, name }, i) => `${stamp(at)} --> ${stamp(entries[i + 1]?.at ?? duration)}\n${name}`,
  );
  return `data:text/vtt;charset=utf-8,${encodeURIComponent(`WEBVTT\n\n${cues.join("\n\n")}\n`)}`;
}
export const captionTrack = track(captions);
export const chapterTrack = track(chapters);
