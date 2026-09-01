# The Improv Exercise Compendium (parent context)

This file captures the framework, vocabulary, and lens behind `skills/improv/`. Unlike the other books, this entry is not a single prose book but a compiled exercise compendium: 261 exercises gathered from five sources, the bulk (209) extracted from Keith Johnstone's *Impro* (1979) and *Impro for Storytellers* (1999), the rest from the Canadian Improv Games library, the Act Your Science workshops (University of Calgary with Loose Moose Theatre), and teambuilding.com. The source compendium lives outside this repo at `/home/k1/public/improv/exercises.log`; every skill's Source section names its original exercise and compendium line. The import trail is in `_process/conversion.log`.

## The parent tradition's stated project

Johnstone's project, inherited by everything here: improvisation is not a talent but a set of trainable perceptions. What blocks people is not a lack of ideas but censorship — of first impulses, of the body, of status behavior, of failure itself. The exercises are machines for removing those blocks. Where the other books in this library teach moves you make inside a conversation or a draft, these teach capacities you drill in a room with other people, so the skills here are practice objects more than procedures: you reach for them as a facilitator, a workshopper, or a player warming up.

## The central frameworks

**Status.** Every interaction carries a status transaction, transmitted through eye contact, space, body, voice, and timing — mostly below awareness. Johnstone's foundational claim: status behavior can be isolated, observed, and played deliberately (high or low, to people, to objects, to the space), and the gap between players can be widened, narrowed, or reversed on purpose. A large fraction of the compendium drills one facet of this.

**Spontaneity.** First answers are usually replaced by "improved" ones; the imagination is policed by a censor that training can distract or overload. The drills here (fast lists, free association, instant emotion) treat the censor, not the idea supply, as the thing to fix.

**Offers and acceptance.** Anything an actor does is an offer; blocking wipes out the partner's premise, and acceptance ("yes", overaccepting, justifying anything) generates material without invention. Learning to receive offers — to define the present you are given rather than the one you planned — is treated as the foundation of listening itself.

**Narrative without plotting.** Stories emerge from platforms (routines) that get interrupted, from promises made to the audience and kept, and from reincorporating shelved material — not from planning ahead. Cancellation, sidetracking, gagging, and wimping are the named failure modes.

**Surrender of control.** Word-at-a-time, One Voice, guided dreams, being worked, being moved: a family of forms that force players to let the story or the group carry them. The target state is being changed by your partner without resistance — "unless you are willing to be changed you might as well be working alone."

**Transformation and character.** Characters come from outside-in triggers (body image, masks, adjectives, Laban qualities, purpose lists), not from psychology. The self is a set of habits that can be swapped.

**Failure as content.** Dying in the Die Game, being killed by the master, failing on purpose: the exercises reframe error as the material of play. "The sooner you make your first five thousand mistakes the sooner you will be able to correct them."

## Vocabulary (named concepts to inherit)

- **Offer / block / accept / overaccept**: the atomic transaction of scene work.
- **Status, high and low**: behavioral (how you play), distinct from social rank (who you are); playable toward people, objects, and the space.
- **Platform**: the stable routine a scene starts from, established so it can be interrupted.
- **Reincorporation**: bringing back shelved material; the standard engine of endings.
- **Cancellation / sidetracking / gagging / wimping / bridging**: the named story-killers.
- **Blind offer**: an offer whose definition is left to the partner.
- **Being obvious**: the instructed alternative to being original; in group forms, the obvious is what synchronizes.
- **Group mind**: the ensemble acting as one organism (One Voice, machines, follow-the-follower).
- **The kinetic dance**: the unconscious mutual adjustment players make; its presence signals real interaction.

## Structure

Six themed sections (status; listening and failure tolerance; storytelling and scene craft; character work; physical and group mind; virtual and party formats), then the Johnstone books chapter by chapter: *Impro* (1979) Status, Spontaneity, and Narrative Skills chapters; *Impro for Storytellers* (1999) chapters 4 (Spontaneity), 7 (Story Games), 8 (Being There), 9 (Filler Games), 10 (Procedures, in three parts: offers and focus; gibberish and status; balloons and audiences), and 12-14 (Character work). Modern and workshop forms are interfiled beside their book originals, marked by source.

## The implicit promise

These exercises deliver their content only in repeated physical practice with other people. Reading them produces vocabulary; doing them produces the capacity. The dependency structure is real and deliberate: Johnstone sequences his exercises (warm-ups before hard forms, acceptance drills before interrogation games, status signals before status scenes), so the graph's `requires` edges encode the tradition's own teaching order, and a curriculum pulled from this book is a workshop syllabus.

## How this entry differs from the prose books

No single author, no chapter saturation process. Extraction was conversion from an already-distilled compendium plus a merge pass (variant families folded into canonical skills, see `_process/merge-map.log`) and a graph pass (typed edges with verbatim evidence, see `_process/graph-candidates.log`). Sections written from source coaching notes are marked by their fidelity to the compendium's own wording rather than chapter-and-line of a book.

## Provenance convention (== markers)

The library's section schema (When to reach for this / Signal it landed / Probe before & after / Failure mode this prevents / Reflection prompts) is the library's, not the compendium's. Within improv skills:

- **Unmarked text is the book's**, verbatim or reframed: it traces to the exercise's Goal, Setup, Rules, Notes, Coaching, or Pitfalls wording in the compendium.
- **`==text==` is ours**: sentences or clauses the library invented, inferred, or added as facilitator framing that the source does not state. Rendered with a subtle background tint in the skills viewer.
- "The move", "Source", "Related skills", and "Worked micro-example" are never marked; they are the source's mechanics and words throughout. Quoted fragments inside marked sentences are still the book's; the tint marks the sentence's framing as ours.
- No content is removed by this marking; it only says whose words did the work.
