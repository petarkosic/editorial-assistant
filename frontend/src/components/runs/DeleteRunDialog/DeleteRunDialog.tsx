import { useMatch, useNavigate } from 'react-router';
import type { RunSummary } from '../../../api/runs';
import { useDeleteRun } from '../../../queries/runs';
import { Button, Dialog, useToast } from '../../ui';
import { runLabel } from '../run-helpers';
import styles from './DeleteRunDialog.module.css';

interface DeleteRunDialogProps {
	/** The run to delete; null keeps the dialog closed. */
	run: RunSummary | null;
	onClose: () => void;
}

export function DeleteRunDialog({ run, onClose }: DeleteRunDialogProps) {
	const deleteRun = useDeleteRun();
	const { notify } = useToast();
	const navigate = useNavigate();
	const openRun = useMatch('/runs/:id');

	const confirm = () => {
		if (!run) return;

		deleteRun.mutate(run.id, {
			onSuccess: () => {
				// Only leave the page if the run you were looking at is the one that went.
				if (openRun?.params.id === run.id) navigate('/runs');
				onClose();
			},
			onError: (error) => {
				notify(error.message, { tone: 'danger' });
				onClose();
			},
		});
	};

	const count = run?.story_count ?? 0;

	return (
		<Dialog
			open={run !== null}
			onOpenChange={(open) => {
				if (!open) onClose();
			}}
			title='Delete this run?'
			description={
				run
					? `“${runLabel(run)}” and its ${count} ${count === 1 ? 'story' : 'stories'}, with every brief, draft and scorecard, will be removed. This can’t be undone.`
					: undefined
			}
		>
			<div className={styles.actions}>
				<Button variant='secondary' onClick={onClose}>
					Cancel
				</Button>
				<Button
					variant='danger'
					onClick={confirm}
					isLoading={deleteRun.isPending}
				>
					Delete run
				</Button>
			</div>
		</Dialog>
	);
}
