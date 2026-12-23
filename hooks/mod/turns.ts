/** Something that is read again and again, by reads that run one after another. */
export type Turns<T> = {
    /**
     * Reads it again, with `read`. While a read is under way, all who ask share the one that follows
     * it, since the one under way may have started before the change that they ask for.
     */
    ask: (read: () => Promise<T>) => Promise<T>
    /** What the last read that was asked for will give; null when none is under way. */
    coming: () => Promise<T> | null
}

export function inTurns<T>(): Turns<T> {
    /** The read that is under way, and the one that will follow it. */
    let reading: Promise<T> | null = null
    let following: Promise<T> | null = null

    const begin = (read: () => Promise<T>): Promise<T> => {
        const mine = read().finally(() => {
            if (reading === mine) reading = null
        })
        reading = mine
        return mine
    }
    return {
        ask: (read) => {
            if (following !== null) return following
            if (reading === null) return begin(read)
            const next = () => {
                following = null
                return begin(read)
            }
            following = reading.then(next, next)
            return following
        },
        coming: () => following ?? reading,
    }
}
