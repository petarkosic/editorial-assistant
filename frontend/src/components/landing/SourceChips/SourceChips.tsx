import styles from './SourceChips.module.css';

export function SourceChips({
	sources,
	className,
}: {
	sources: string[];
	className?: string;
}) {
	return (
		<div className={[styles.chips, className].filter(Boolean).join(' ')}>
			{sources.map((name) => (
				<span key={name} className={styles.chip}>
					{name}
				</span>
			))}
		</div>
	);
}
