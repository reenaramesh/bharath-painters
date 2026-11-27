import { Button } from 'react-native-paper';
import { Heading, Screen, State, styles } from '../src/components/ui';
import { useApp } from '../src/providers/AppProvider';
import { CustomerWorkspaceScreen } from '../src/screens/CustomerWorkspaceScreen';
import { PainterWorkspaceScreen } from '../src/screens/PainterWorkspaceScreen';
export default function RoleScreen() {
  const { user, logout } = useApp();
  if (user?.role === 'PAINTER') return <PainterWorkspaceScreen />;
  if (user?.role === 'CUSTOMER') return <CustomerWorkspaceScreen />;
  const label = user?.role === 'SUPPORT' ? 'Support' : 'Admin';
  return <Screen><Heading title={`${label} workspace`} /><State title="Your account is connected" description="This first mobile release includes the Contractor, Painter, and Customer dashboards. Support & Admin tools remain on the web application." /><Button mode="outlined" onPress={() => void logout()} contentStyle={styles.control}>Sign out</Button></Screen>;
}
