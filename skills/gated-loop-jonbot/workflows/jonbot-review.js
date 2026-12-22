/** ---
name: jonbot-review
description: Run the verifier and critic at the same time on the current milestone, each seeing only its own packet
when_to_use: After gate.py has written the review packets
phase: Review -- The verifier and the critic work apart
--- */

const text = { type: "string" };
const rows = (properties) => ({ type: "array", items: { type: "object", required: Object.keys(properties), properties } });
const schema = {
  type: "object",
  required: ["role", "reviewer", "version", "criteria", "findings", "attacks", "signals"],
  properties: {
    role: text, reviewer: text, version: text,
    criteria: rows({ id: text, result: text, evidence: text }),
    findings: rows({ severity: text, where: text, what: text, repro: text }),
    attacks: { type: "array", items: text },
    signals: rows({ id: text, ok: text, why: text }),
  },
};
const criticModel = "CRITIC_MODEL";

export default async function jonbotReview() {
  const ask = (role, model) =>
    host.agent(
      `Read .jonbot/active to find the current run, then read .jonbot/runs/<that run>/packets/${role}.md and do exactly what it says. ` +
        `Answer with only the JSON it asks for. Use an empty list for anything it does not ask you for. Name yourself jonbot-${role} and your model.`,
      { label: `Review/${role}`, readonly: true, schema, ...(model ? { model } : {}) },
    ).wait();
  const [verifier, critic] = await Promise.all([ask("verifier", ""), ask("critic", criticModel)]);
  const answer = (r) => (r.status === "completed" ? r.structured ?? r.text : { problem: `the reviewer did not finish (${r.status})` });
  return JSON.stringify({ next: "Save each answer unchanged in its own file under .jonbot/tmp/, then run gate.py review on each", verifier: answer(verifier), critic: answer(critic) }, null, 2);
}
