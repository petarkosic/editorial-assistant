import { BrandLink } from '../../BrandLink/BrandLink';
import { Container } from '../Container/Container';
import { LinkButton } from '../../LinkButton/LinkButton';
import styles from './LandingNav.module.css';

export function LandingNav() {
	return (
		<Container as='header' className={styles.nav}>
			<BrandLink />
			<nav className={styles.links}>
				<a href='#how' className={styles.anchor}>
					How it works
				</a>
				<a href='#features' className={styles.anchor}>
					Features
				</a>
				<LinkButton to='/runs' size='sm'>
					Open app
				</LinkButton>
			</nav>
		</Container>
	);
}
