# Dry Run

Dry Run tests conversational agents by holding whole multi-turn conversations with them, then deciding whether each conversation succeeded.

## Language

### The thing under test

**Agent**:
The conversational program being tested. It replies to user messages and may call Tools along the way.
_Avoid_: bot, SUT, model, assistant

**Tool**:
An action the Agent can take outside the conversation, such as looking up or refunding an order.
_Avoid_: function, skill

**Tool call**:
One use of a Tool by the Agent: the tool's name, the arguments, and what the tool returned.
_Avoid_: function call, action

**World state**:
The records the Agent's Tools read and change, such as orders and refunds. It's what actually happened, as opposed to what the Agent said happened.
_Avoid_: end state, fake DB, agent state

**Visible reply**:
The part of an Agent's turn the user actually sees. It excludes Tool calls and internal reasoning.
_Avoid_: output, response, visible_output_text

### Scenarios and conversations

**Scenario**:
One test: who the user is, how the conversation starts, and what success looks like.
_Avoid_: test case, eval, example

**Script**:
A fixed sequence of user messages for a Scenario that doesn't need a simulated user.
_Avoid_: canned conversation

**Persona**:
A description of a simulated user: their Goal, their tone, what they know, and how readily they reveal their Goal.
_Avoid_: profile, character

**Goal**:
What the user is trying to get done in a Scenario. It's hidden from the Agent unless the user reveals it.
_Avoid_: task, intent, objective

**Simulated user**:
The LLM that plays a Persona, seeing only the Agent's Visible replies.
_Avoid_: synthetic user, fake customer, user simulator

**Transcript**:
The full record of one conversation: user messages, Visible replies, Tool calls with their results, and the final World state.
_Avoid_: trace, log, history

### Runs

**Rep**:
One execution of a Scenario. A Scenario is run several Reps because Agents are not deterministic.
_Avoid_: trial, attempt, sample

**Run**:
Every Rep of a set of Scenarios against one fixed version of the Agent.
_Avoid_: suite run, execution, batch

**Baseline**:
A Run deliberately chosen as the reference that later Runs are compared against.
_Avoid_: golden run, previous run, last good

**Regression**:
A Scenario that passes clearly less often than it did in the Baseline, by more than run-to-run noise explains.
_Avoid_: failure, breakage

**Error**:
A Rep that could not be completed because of a harness or model-server problem. It is neither a pass nor a fail.
_Avoid_: crash, failure

### Grading

**Claim**:
One statement about a conversation that is either true or false, such as "order 1234 was refunded". Its truth is what actually happened. Checks and Judges only estimate it.
_Avoid_: expectation, assertion, requirement

**Check**:
A way of deciding a Claim in code, from a Transcript or the World state.
_Avoid_: assertion, deterministic score, metric

**Criterion**:
A way of deciding a Claim in plain English, decided true or false by a Judge.
_Avoid_: rubric, dimension, requirement

**Judge**:
The LLM that decides Criteria.
_Avoid_: grader, evaluator, LLM-as-judge

**Verdict**:
The true/false answer, with a one-line reason, that a Check or Judge gives for one Transcript.
_Avoid_: score, grade, result

**Judge view**:
What the Judge is shown: the chat only, or the chat plus Tool calls.
_Avoid_: context, visibility mode

### The judge experiment

**Mutation**:
A copy of a known-good Transcript with exactly one deliberate mistake introduced, so that the true value of each Claim is known by construction.
_Avoid_: planted mistake, perturbation, fault injection

**Mistake category**:
The kind of error a Mutation introduces, such as a wrong tool, a wrong argument, or an action claimed but never done.
_Avoid_: failure mode, error type

**Disagreement**:
A Claim on which a Check and a Judge return different Verdicts for the same Transcript.
_Avoid_: mismatch, conflict

**False pass**:
A Verdict of true for a Claim that is actually false. When "positive" means "passed", this is a false positive.
_Avoid_: false positive (ambiguous here)

**False fail**:
A Verdict of false for a Claim that is actually true. When "positive" means "passed", this is a false negative.
_Avoid_: false negative (ambiguous here)

**Referee**:
Whoever decides a Claim's truth for a Disagreement that has no known answer: Claude in an interactive session, spot-checked by a human.
_Avoid_: adjudicator, oracle, arbiter
