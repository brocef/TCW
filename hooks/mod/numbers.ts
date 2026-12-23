/**
 * A question's number with two parts or more, standing as a word of its own. It
 * starts the text or follows a space or an opening mark. It ends the text, or comes
 * before a space or a mark. "4.5.0" does not hold 4.5, nor "3.1-3.4" the number 3.1.
 */
const NUMBER =
    /(?<![^\s([{,;:"'*_“‘«#])\d+(?:\.\d+)+(?=$|[\s,;:)\]}!?"'*_”’»=…]|\.(?!\d)|-(?=\s|$)|[–—](?!\d))/g

/** The question numbers a text names, each once, in the order of the text. */
export function numbersIn(text: string): string[] {
    return [...new Set(text.match(NUMBER) ?? [])]
}

/** Puts numbers in order: 2.9 comes before 2.10. */
export function byNumber(one: string, other: string): number {
    const left = one.split(".")
    const right = other.split(".")
    for (const [at, part] of left.entries()) {
        const difference = Number(part) - Number(right[at] ?? -1)
        if (difference !== 0) return difference
    }
    return left.length - right.length
}
