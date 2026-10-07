import type { ReactNode } from 'react';
import { WarningIcon } from '../icons';
import styles from './FlagNote.module.css';

interface FlagNoteProps {
	children: ReactNode;
	size?: 'md' | 'sm';
	className?: string;
}

export function FlagNote({ children, size = 'md', className }: FlagNoteProps) {
	const classes = [styles.flag, size === 'sm' && styles.sm, className]
		.filter(Boolean)
		.join(' ');

	return (
		<div className={classes}>
			<WarningIcon />
			<span>{children}</span>
		</div>
	);
}
