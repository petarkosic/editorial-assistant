import type { SVGAttributes } from 'react';
import { ICONS, type IconDef, type IconName } from './icons';

export interface IconProps extends Omit<
	SVGAttributes<SVGSVGElement>,
	'width' | 'height' | 'strokeWidth'
> {
	name: IconName;
	/** Width and height in px. */
	size?: number;
	strokeWidth?: number;
}

/**
 * A decorative icon in the app's one stroke style, coloured by the surrounding
 * text. It is hidden from screen readers; put the accessible name on the
 * button or link that contains it (aria-label or visible text). Any other SVG
 * attribute (className, data-*) is passed through.
 */
export function Icon({ name, size = 16, strokeWidth, ...rest }: IconProps) {
	const def: IconDef = ICONS[name];

	return (
		<svg
			width={size}
			height={size}
			viewBox='0 0 24 24'
			fill='none'
			stroke='currentColor'
			strokeWidth={strokeWidth ?? def.strokeWidth ?? 2}
			strokeLinecap='round'
			strokeLinejoin='round'
			aria-hidden='true'
			focusable='false'
			{...rest}
		>
			{def.paths.map((d) => (
				<path key={d} d={d} />
			))}
		</svg>
	);
}
