/** 42 -> "42s", 60 -> "1m", 72 -> "1m 12s", 3600 -> "1h", 3700 -> "1h 1m". */
export function formatDuration(totalSeconds: number): string {
	const seconds = Math.max(0, Math.floor(totalSeconds));

	if (seconds < 60) return `${seconds}s`;

	const minutes = Math.floor(seconds / 60);
	if (minutes < 60) {
		const rest = seconds % 60;

		return rest === 0 ? `${minutes}m` : `${minutes}m ${rest}s`;
	}

	const hours = Math.floor(minutes / 60);
	const restMinutes = minutes % 60;

	return restMinutes === 0 ? `${hours}h` : `${hours}h ${restMinutes}m`;
}
