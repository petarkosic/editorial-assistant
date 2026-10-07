import type { ReactNode } from 'react';
import styles from './SectionHeading.module.css';

export function Eyebrow({ children }: { children: ReactNode }) {
	return <p className={styles.eyebrow}>{children}</p>;
}

export function SectionHeading({
	eyebrow,
	children,
}: {
	eyebrow: string;
	children: ReactNode;
}) {
	return (
		<>
			<Eyebrow>{eyebrow}</Eyebrow>
			<h2 className={styles.title}>{children}</h2>
		</>
	);
}
