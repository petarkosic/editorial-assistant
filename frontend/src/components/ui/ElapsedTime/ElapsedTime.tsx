import { useEffect, useState } from 'react';
import { formatDuration } from '../../../lib/formatDuration';
import styles from './ElapsedTime.module.css';

export interface ElapsedTimeProps {
	/** Seconds elapsed as the server saw them when the data was fetched. */
	seconds: number | null | undefined;
	/** Keep counting up between fetches. Leave off for a finished duration. */
	running?: boolean;
	/** When `seconds` was fetched (react-query's `dataUpdatedAt`). */
	since?: number;
	/** Text before the time, e.g. "Researched in". */
	prefix?: string;
}

/**
 * A muted duration.
 * Running: starts from the server's figure and ticks every
 * second from the moment it arrived, so the browser clock is never compared to
 * the server's.
 * Finished: just the fixed number.
 */
export function ElapsedTime({
	seconds,
	running = false,
	since,
	prefix,
}: ElapsedTimeProps) {
	const [, tick] = useState(0);

	useEffect(() => {
		if (!running) return;

		const id = window.setInterval(() => tick((n) => n + 1), 1000);

		return () => window.clearInterval(id);
	}, [running]);

	if (seconds == null) return null;

	const drift = running && since ? (Date.now() - since) / 1000 : 0;

	return (
		<span className={styles.time}>
			{prefix ? `${prefix} ` : null}
			{formatDuration(seconds + drift)}
		</span>
	);
}
