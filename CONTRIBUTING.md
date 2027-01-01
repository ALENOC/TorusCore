<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
[TorusCore](README.md) / Contributing

# Contributing

TorusCore is made by one person, part time. Every correction and every independent review helps.

## Report something

Use [the issue forms](https://github.com/ALENOC/TorusCore/issues/new/choose). Free-form issues are switched off, because a complete report can be checked much faster.

| Form | Use it for |
| :--- | :--- |
| Design error | A mistake in schematics, boards, parts list or mechanics |
| Independent review | The result of a review, also when everything is correct |
| Simulation or calculation | A number or a model that does not look right |
| Document or translation | A wrong, unclear or badly translated text |
| Proposal | An idea for a change |

Three rules:

1. **One problem for each issue.**
2. **Say exactly where it is:** revision, sheet, part reference, net or coordinates.
3. **Give a source:** data sheet page, standard, calculation or simulation.

## What happens next

1. The report is checked against the source you gave.
2. If it is right, the issue gets a severity and stays open until the fix is in the repository.
3. If it is not, you get the reason and the issue is closed. You can always answer with new data.

Answers can take some days.

## Send a change

Open an issue first, so nobody works on the same thing twice. Then send a pull request that links it.

- **Boards and schematics:** use KiCad 10. ERC and DRC must give 0 errors. Board files cannot be merged by hand, so send one change at a time.
- **Calculations:** add the command that repeats the result.
- **Text:** the English pages are the reference. Update them first, then the translations.

Your change is published under the licence of the folder it goes into. See [LICENSING.md](LICENSING.md).
