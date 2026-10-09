/**
 * Every icon in the app, as SVG path data on a 24x24 grid, drawn with one
 * stroke style (2px, round caps and joins, currentColor). To add an icon, add
 * an entry here; <Icon name="..." /> picks it up and the name is type-checked.
 *
 * Paths follow the Lucide/Feather set, so more can be copied in from there.
 */
export interface IconDef {
	paths: readonly string[];
	/** Only for icons that need a different weight, e.g. dots. */
	strokeWidth?: number;
}

export const ICONS = {
	// actions
	trash: {
		paths: [
			'M3 6h18',
			'M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2',
			'M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6',
			'M10 11v6',
			'M14 11v6',
		],
	},
	pencil: {
		paths: [
			'M12 20h9',
			'M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z',
		],
	},
	download: {
		paths: [
			'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4',
			'M7 10l5 5 5-5',
			'M12 15V3',
		],
	},
	plus: { paths: ['M12 5v14', 'M5 12h14'] },
	close: { paths: ['M18 6L6 18', 'M6 6l12 12'] },
	check: { paths: ['M5 12.5l4.5 4.5L19 7.5'] },
	more: { paths: ['M5 12h.01', 'M12 12h.01', 'M19 12h.01'], strokeWidth: 3.6 },
	menu: { paths: ['M4 7h16', 'M4 12h16', 'M4 17h16'] },

	// direction
	arrowUp: { paths: ['M12 19V5', 'M5 12l7-7 7 7'] },
	arrowDown: { paths: ['M12 5v14', 'M19 12l-7 7-7-7'] },
	arrowRight: { paths: ['M5 12h14', 'M13 6l6 6-6 6'] },
	chevronDown: { paths: ['M6 9l6 6 6-6'] },
	chevronLeft: { paths: ['M15 18l-6-6 6-6'] },
	chevronRight: { paths: ['M9 6l6 6-6 6'] },
	externalLink: { paths: ['M7 17L17 7', 'M7 7h10v10'] },

	// content
	book: {
		paths: [
			'M4 19.5A2.5 2.5 0 0 1 6.5 17H20',
			'M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z',
		],
	},
	shieldCheck: {
		paths: ['M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z', 'M9 12l2 2 4-4'],
	},
	barChart: { paths: ['M18 20V10', 'M12 20V4', 'M6 20v-6'] },
	link: {
		paths: [
			'M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71',
			'M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71',
		],
	},
	flag: {
		paths: [
			'M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z',
			'M4 22v-7',
		],
	},
	clock: { paths: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z', 'M12 6v6l4 2'] },
	search: {
		paths: ['M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z', 'M21 21l-4.3-4.3'],
	},
	file: {
		paths: [
			'M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z',
			'M14 3v5h5',
		],
	},
	warning: {
		paths: [
			'M12 9v4',
			'M12 17h.01',
			'M10.29 3.86l-8.18 14.14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.89-2.99L13.71 3.86a2 2 0 0 0-3.42 0z',
		],
	},
} as const satisfies Record<string, IconDef>;

export type IconName = keyof typeof ICONS;
