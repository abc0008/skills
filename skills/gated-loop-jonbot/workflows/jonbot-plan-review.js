/** ---
name: jonbot-plan-review
description: Have three readers look for holes in the plan before it is locked, then merge what holds up
when_to_use: After gate.py packet plan
phase: Read -- Three readers, one angle each
phase: Merge -- The critic keeps what it can confirm
--- */

const text = { type: "string" };
const schema = {
  type: "object",
  required: ["role", "reviewer", "version", "requirements", "signals", "findings"],
  properties: {
    role: text, reviewer: text, version: text,
    requirements: { type: "array", items: { type: "object", required: ["id", "result", "evidence"], properties: { id: text, result: text, evidence: text } } },
    signals: { type: "array", items: { type: "object", required: ["id", "ok", "why"], properties: { id: text, ok: text, why: text } } },
    findings: { type: "array", items: { type: "object", required: ["severity", "where", "what", "repro"], properties: { severity: text, where: text, what: text, repro: text } } },
  },
};
const criticModel = "CRITIC_MODEL";
const packet = "Read .jonbot/active to find the current run, then read .jonbot/runs/<that run>/packets/plan.md, and everything it tells you to read.";

export default async function jonbotPlanReview() {
  const angles = [
    "requirements whose number, unit, sign, direction, condition, scope or strength is not exactly what the original words say, and anything the ask or spec wants that is missing, including in tables, notes and drawings",
    "checks that could pass while the requirement is not met, and expected values that do not follow from the spec",
    "questions the person should have been asked, things added that nobody asked for, and inputs or load cases the work will need that the spec does not give",
  ];
  const notes = await Promise.all(angles.map((angle, i) =>
    host.agent(`${packet} Look only for ${angle}. List each one with the spec line or criterion it concerns.`, { label: `Read/${i + 1}`, readonly: true }).wait()));
  const found = notes.filter((n) => n.status === "completed").map((n) => n.text);
  const final = await host.agent(
    `${packet} Do what the packet says. Other readers left these notes. They are leads, so confirm each against the spec and drop what does not hold up:\n\n${found.join("\n\n---\n\n")}\n\n` +
      "Name yourself jonbot-critic and your model. Answer with only the JSON the packet asks for.",
    { label: "Merge/critic", readonly: true, schema, ...(criticModel ? { model: criticModel } : {}) },
  ).wait();
  return JSON.stringify(final.status === "completed" ? final.structured ?? final.text : { problem: `the critic did not finish (${final.status})` }, null, 2);
}
