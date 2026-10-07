import type { ReactNode } from 'react';
import { Link } from 'react-router';
import styles from './LinkButton.module.css';

interface LinkButtonProps {
	/** In-app route. */
	to?: string;
	/** Same-page anchor or external URL. */
	href?: string;
	variant?: 'primary' | 'secondary';
	size?: 'md' | 'sm';
	children: ReactNode;
}

export function LinkButton({
	to,
	href,
	variant = 'primary',
	size = 'md',
	children,
}: LinkButtonProps) {
	const className = [styles.button, styles[variant], size === 'sm' && styles.sm]
		.filter(Boolean)
		.join(' ');

	return to ? (
		<Link to={to} className={className}>
			{children}
		</Link>
	) : (
		<a href={href} className={className}>
			{children}
		</a>
	);
}
