import { useState } from 'react';
import { Button, Dialog } from '../../ui';
import { sourceHost } from '../run-helpers';
import styles from './CitedSources.module.css';

interface CitedSourcesProps {
	urls: string[];
	/** How many sources to show inline before the rest go behind "View all". */
	limit?: number;
}

/** The pages a draft cites: a few as chips, and the full list in a dialog. */
export function CitedSources({ urls, limit = 3 }: CitedSourcesProps) {
	const [open, setOpen] = useState(false);
	const shown = urls.slice(0, limit);
	const hasMore = urls.length > limit;

	return (
		<>
			<div className={styles.chips}>
				{shown.map((url) => (
					<a
						key={url}
						className={styles.chip}
						href={url}
						target='_blank'
						rel='noreferrer'
						title={url}
					>
						{sourceHost(url)}
					</a>
				))}
				{hasMore ? (
					<Button variant='secondary' size='sm' onClick={() => setOpen(true)}>
						See all
					</Button>
				) : null}
			</div>

			<Dialog
				open={open}
				onOpenChange={setOpen}
				title='Sources'
				description={`${urls.length} pages were cited in this draft.`}
			>
				<ul className={styles.list}>
					{urls.map((url) => (
						<li key={url}>
							<span className={styles.host}>{sourceHost(url)}</span>
							<a
								className={styles.url}
								href={url}
								target='_blank'
								rel='noreferrer'
							>
								{url}
							</a>
						</li>
					))}
				</ul>
			</Dialog>
		</>
	);
}
