import type { ReactNode } from 'react';
import styles from './InfoCard.module.css';

interface InfoCardProps {
	/** Mini app snippet shown full-bleed across the top of the card. */
	visual: ReactNode;
	/** Oversized number or icon tucked behind the text in the bottom-right. */
	watermark: ReactNode;
	watermarkKind: 'number' | 'icon';
	title: string;
	body: string;
	/** Optional one-line note pinned to the bottom of the card. */
	tag?: string;
	surface?: 'ivory' | 'white';
}

export function InfoCardGrid({ children }: { children: ReactNode }) {
	return <div className={styles.grid}>{children}</div>;
}

export function InfoCard({
	visual,
	watermark,
	watermarkKind,
	title,
	body,
	tag,
	surface = 'ivory',
}: InfoCardProps) {
	return (
		<div className={styles.card} data-surface={surface}>
			<div className={styles.visual} aria-hidden='true'>
				{visual}
			</div>
			<span
				className={styles.watermark}
				data-kind={watermarkKind}
				aria-hidden='true'
			>
				{watermark}
			</span>
			<h3 className={styles.title}>{title}</h3>
			<p className={styles.text}>{body}</p>
			{tag ? <p className={styles.tag}>{tag}</p> : null}
		</div>
	);
}
