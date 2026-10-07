import { Link } from 'react-router';
import { BrandMark } from '../../ui';
import styles from './BrandLink.module.css';

export function BrandLink() {
	return (
		<Link to='/' className={styles.brand}>
			<BrandMark />
			<span className={styles.name}>Editorial Assistant</span>
		</Link>
	);
}
