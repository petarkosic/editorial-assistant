import { Icon } from '../../ui';
import { Container } from '../Container/Container';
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
					Start a run <Icon name='arrowRight' strokeWidth={2.4} />
				</LinkButton>
			</div>
		</Container>
	);
}
