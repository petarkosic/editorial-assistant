import type { HTMLAttributes } from 'react';
import styles from './Container.module.css';

interface ContainerProps extends HTMLAttributes<HTMLElement> {
	as?: 'div' | 'section' | 'header' | 'footer';
}

export function Container({
	as: Tag = 'div',
	className,
	...rest
}: ContainerProps) {
	return (
		<Tag
			className={[styles.wrap, className].filter(Boolean).join(' ')}
			{...rest}
		/>
	);
}
