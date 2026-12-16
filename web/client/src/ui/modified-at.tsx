/** A value that is only a date, with no time: a work item's `created`. */
const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/

/** JavaScript reads a bare date as midnight UTC, which west of UTC is the
 * evening before. So a date-only value is formatted in UTC, which gives back
 * its own calendar day in every zone, and with no time, because it has none.
 * A value with a time is a moment, shown in the browser's own zone. */
function formatted(value: string) {
    if (DATE_ONLY.test(value)) {
        return new Intl.DateTimeFormat(undefined, {
            dateStyle: "medium",
            timeZone: "UTC",
        }).format(new Date(value))
    }
    return new Intl.DateTimeFormat(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
    }).format(new Date(value))
}

export function ModifiedAt({ value }: { value?: string }) {
    return (
        <time className="modified-at" dateTime={value}>
            Modified at {value ? formatted(value) : "Unknown"}
        </time>
    )
}

/** A work item's date: when it was created. Work items carry no modified
 * time. */
export function CreatedAt({ value }: { value?: string }) {
    return (
        <time className="modified-at" dateTime={value || undefined}>
            Created {value ? formatted(value) : "at an unknown time"}
        </time>
    )
}
