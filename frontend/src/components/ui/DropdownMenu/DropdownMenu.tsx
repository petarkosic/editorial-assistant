import type { ReactNode } from 'react';
import * as RadixMenu from '@radix-ui/react-dropdown-menu';
import styles from './DropdownMenu.module.css';

export interface DropdownMenuItem {
	label: string;
	onSelect: () => void;
	tone?: 'default' | 'danger';
	disabled?: boolean;
	/** Small icon shown at the right end of the row (e.g. <Icon name='trash' />). */
	icon?: ReactNode;
}

export interface DropdownMenuProps {
	trigger: ReactNode;
	items: DropdownMenuItem[];
	align?: 'start' | 'end';
}

export function DropdownMenu({
	trigger,
	items,
	align = 'end',
}: DropdownMenuProps) {
	return (
		<RadixMenu.Root>
			<RadixMenu.Trigger asChild>{trigger}</RadixMenu.Trigger>
			<RadixMenu.Portal>
				<RadixMenu.Content
					className={styles.content}
					align={align}
					sideOffset={6}
				>
					{items.map((item) => (
						<RadixMenu.Item
							key={item.label}
							className={styles.item}
							data-tone={item.tone ?? 'default'}
							disabled={item.disabled}
							onSelect={item.onSelect}
						>
							{item.label}
							{item.icon ? (
								<span className={styles.icon} aria-hidden='true'>
									{item.icon}
								</span>
							) : null}
						</RadixMenu.Item>
					))}
				</RadixMenu.Content>
			</RadixMenu.Portal>
		</RadixMenu.Root>
	);
}
