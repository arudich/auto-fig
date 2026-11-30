"""Controlled language for reviewer prose."""

STE = """Write all reviewer prose in ASD-STE100 Simplified Technical English, Issue 9.
Use approved words in their approved meanings and consistent terms for the same feature.
Keep necessary technical names, values, symbols and exact quotations from the figure.
Use active sentences. Limit descriptions to 25 words per sentence.
Use commands with one action per sentence for instructions. Limit these sentences to 20 words.
Use short steps in their working order. Keep JSON field names and decision values unchanged.
If a replacement headline is required, use a short Title Case phrase."""


def with_ste(contract):
    return contract if STE in contract else contract.rstrip()+'\n\n'+STE
