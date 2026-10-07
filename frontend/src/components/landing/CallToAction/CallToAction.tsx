import { Container } from '../Container/Container';
import { ArrowIcon } from '../icons';
import { LinkButton } from '../../LinkButton/LinkButton';
import styles from './CallToAction.module.css';

export function CallToAction() {
	return (
		<Container as='section' className={styles.section}>
			<div className={styles.cta}>
				<h2 className={styles.title}>Ready for your first run?</h2>
				<p className={styles.text}>
					Pick a source, let the scout work, and review the results in minutes.
				</p>
				<LinkButton to='/runs'>
					Start a run <ArrowIcon />
				</LinkButton>
			</div>
		</Container>
	);
}
