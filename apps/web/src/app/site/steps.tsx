import { StoryRail } from "./controls";
import { Flow } from "./sections";

// How it works: the landing's six steps, with a rail that follows the reader.
const labels = [
  "Learn your signal",
  "Unlock the key",
  "Create the account",
  "Sign the payment",
  "Send a heartbeat",
  "Recover",
];
export function HowItWorks() {
  return <Flow head={false} rail={<StoryRail labels={labels} />} />;
}
