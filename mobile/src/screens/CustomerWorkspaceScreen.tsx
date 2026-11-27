import { useCallback, useEffect, useState } from 'react';
import { ScrollView, View } from 'react-native';
import { Button, Card, Text, TextInput } from 'react-native-paper';
import { api, useApp } from '../providers/AppProvider';
import { Heading, Screen, State, styles } from '../components/ui';
import { formatINR } from '../core/navigation';

type Tab = 'OVERVIEW' | 'PROPERTIES' | 'QUOTATIONS' | 'SCHEDULES' | 'INVOICES';

type DashboardData = {
  customer_name?: string;
  counts?: Record<string, number>;
  upcoming_site_visits?: { id: number; reference_no: string; scheduled_date: string; scheduled_time?: string; status: string; property_name?: string; contractor_name?: string }[];
  my_contractors?: { id: number; contractor?: { business_name?: string } }[];
};
type ConnectionReq = { id: number; status: string; contractor?: { business_name?: string; bharath_id?: string } };
type PropertyRow = { id: number; name?: string; property_type: string; city?: string; contractor_name?: string };
type QuotationRow = { id: number; quotation_number: string; status: string; grand_total: string; contractor_name?: string; property_name?: string };
type ScheduleRow = { id: number; quotation_number: string; status: string; start_date: string; end_date: string; contractor?: string; customer_signoff_status?: string };
type InvoiceRow = { id: number; invoice_number: string; status: string; grand_total: string; balance_due?: string; invoice_date?: string };

export function CustomerWorkspaceScreen() {
  const { user, logout } = useApp();
  const [tab, setTab] = useState<Tab>('OVERVIEW');
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [requests, setRequests] = useState<ConnectionReq[]>([]);
  const [properties, setProperties] = useState<PropertyRow[]>([]);
  const [quotations, setQuotations] = useState<QuotationRow[]>([]);
  const [schedules, setSchedules] = useState<ScheduleRow[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRow[]>([]);
  const [reworkScheduleId, setReworkScheduleId] = useState<number | null>(null);
  const [reworkNote, setReworkNote] = useState('');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const load = useCallback(async () => {
    if (!user) return;
    setError('');
    const [dRes, rRes, pRes, qRes, sRes, iRes] = await Promise.allSettled([
      api.get<DashboardData>('/quotations/customer-portal/dashboard/'),
      api.get<ConnectionReq[]>('/quotations/customer/connection-requests/'),
      api.get<PropertyRow[]>('/quotations/customer-portal/properties/'),
      api.get<QuotationRow[]>('/quotations/customer-portal/quotations/'),
      api.get<ScheduleRow[]>('/jobs/work-schedules/'),
      api.get<InvoiceRow[]>('/quotations/customer-portal/invoices/'),
    ]);
    if (dRes.status === 'fulfilled') setDashboard(dRes.value);
    else setError('Dashboard could not be loaded.');
    if (rRes.status === 'fulfilled') setRequests((rRes.value || []).filter((r) => ['PENDING', 'RECONNECT_PENDING'].includes(r.status)));
    if (pRes.status === 'fulfilled') setProperties(Array.isArray(pRes.value) ? pRes.value : []);
    if (qRes.status === 'fulfilled') setQuotations(Array.isArray(qRes.value) ? qRes.value : []);
    if (sRes.status === 'fulfilled') setSchedules(Array.isArray(sRes.value) ? sRes.value : []);
    if (iRes.status === 'fulfilled') setInvoices(Array.isArray(iRes.value) ? iRes.value : []);
  }, [user]);

  useEffect(() => {
    void load();
  }, [load]);

  async function respondConnection(id: number, action: 'accept' | 'reject') {
    setBusyId(`conn-${id}`);
    setError('');
    try {
      await api.request(`/quotations/customer/connection-requests/${id}/${action}/`, {});
      setNotice(action === 'accept' ? 'Contractor connected.' : 'Connection request declined.');
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Request could not be updated.');
    } finally {
      setBusyId(null);
    }
  }

  async function respondQuotation(id: number, action: 'APPROVE' | 'REJECT') {
    setBusyId(`quote-${id}`);
    setError('');
    try {
      await api.request(`/quotations/customer-portal/quotations/${id}/action/`, { action });
      setNotice(action === 'APPROVE' ? 'Quotation approved.' : 'Quotation declined.');
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Quotation could not be updated.');
    } finally {
      setBusyId(null);
    }
  }

  async function signoffSchedule(id: number, action: 'APPROVE' | 'REQUEST_REWORK') {
    if (action === 'REQUEST_REWORK' && !reworkNote.trim()) {
      setError('Enter the rework details before submitting.');
      return;
    }
    setBusyId(`sched-${id}`);
    setError('');
    try {
      await api.request(`/jobs/work-schedules/${id}/customer-signoff/`, {
        action,
        ...(action === 'REQUEST_REWORK' ? { note: reworkNote.trim() } : {}),
      });
      setReworkScheduleId(null);
      setReworkNote('');
      setNotice(action === 'APPROVE' ? 'Work completion approved.' : 'Rework request sent to contractor.');
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Sign-off could not be saved.');
    } finally {
      setBusyId(null);
    }
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: 'OVERVIEW', label: 'Overview' },
    { id: 'PROPERTIES', label: 'Properties' },
    { id: 'QUOTATIONS', label: 'Quotations' },
    { id: 'SCHEDULES', label: 'Schedules' },
    { id: 'INVOICES', label: 'Invoices' },
  ];

  return (
    <Screen>
      <Heading title={dashboard?.customer_name ? `Welcome, ${dashboard.customer_name}` : 'Customer portal'} subtitle="Properties, site visits, quotations, work progress & invoices" />
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8, paddingBottom: 8 }}>
        {tabs.map((t) => (
          <Button key={t.id} mode={tab === t.id ? 'contained' : 'outlined'} onPress={() => setTab(t.id)} contentStyle={styles.control}>
            {t.label}
          </Button>
        ))}
      </ScrollView>

      {error ? <Text style={{ color: '#b91c1c', marginBottom: 8 }}>{error}</Text> : null}
      {notice ? <Text style={{ color: '#15803d', marginBottom: 8 }}>{notice}</Text> : null}

      {tab === 'OVERVIEW' && (
        <View style={{ gap: 12 }}>
          {requests.map((req) => (
            <Card key={req.id} mode="outlined">
              <Card.Title title="Contractor connection request" subtitle={req.contractor?.business_name || 'Verified contractor'} />
              <Card.Actions>
                <Button mode="contained" disabled={busyId === `conn-${req.id}`} onPress={() => void respondConnection(req.id, 'accept')}>Accept</Button>
                <Button mode="outlined" disabled={busyId === `conn-${req.id}`} onPress={() => void respondConnection(req.id, 'reject')}>Decline</Button>
              </Card.Actions>
            </Card>
          ))}
          <Card mode="outlined">
            <Card.Title title="Upcoming site visits" />
            <Card.Content style={{ gap: 8 }}>
              {dashboard?.upcoming_site_visits?.length ? (
                dashboard.upcoming_site_visits.map((v) => (
                  <Text key={v.id}>{v.reference_no} · {v.scheduled_date} · {v.property_name || 'Site visit'} ({v.status})</Text>
                ))
              ) : (
                <Text>No upcoming site visits scheduled.</Text>
              )}
            </Card.Content>
          </Card>
          <Button mode="outlined" onPress={() => void logout()} contentStyle={styles.control}>Sign out</Button>
        </View>
      )}

      {tab === 'PROPERTIES' && (
        <View style={{ gap: 12 }}>
          {properties.length ? properties.map((p) => (
            <Card key={p.id} mode="outlined">
              <Card.Title title={p.name || p.property_type} subtitle={[p.city, p.contractor_name].filter(Boolean).join(' · ')} />
            </Card>
          )) : <State title="No properties yet" description="Properties shared by your contractor appear here." />}
        </View>
      )}

      {tab === 'QUOTATIONS' && (
        <View style={{ gap: 12 }}>
          {quotations.length ? quotations.map((q) => (
            <Card key={q.id} mode="outlined">
              <Card.Title title={q.quotation_number} subtitle={`${q.status} · ${formatINR(q.grand_total)}`} />
              {['SENT', 'VIEWED'].includes(q.status) && (
                <Card.Actions>
                  <Button mode="contained" disabled={busyId === `quote-${q.id}`} onPress={() => void respondQuotation(q.id, 'APPROVE')}>Approve</Button>
                  <Button mode="outlined" disabled={busyId === `quote-${q.id}`} onPress={() => void respondQuotation(q.id, 'REJECT')}>Decline</Button>
                </Card.Actions>
              )}
            </Card>
          )) : <State title="No quotations yet" description="Quotations sent by your contractor appear here." />}
        </View>
      )}

      {tab === 'SCHEDULES' && (
        <View style={{ gap: 12 }}>
          {schedules.length ? schedules.map((s) => (
            <Card key={s.id} mode="outlined">
              <Card.Title title={s.quotation_number} subtitle={`${s.start_date} to ${s.end_date} · ${s.status}`} />
              {s.status === 'COMPLETED' && s.customer_signoff_status !== 'APPROVED' && (
                <Card.Content style={{ gap: 8 }}>
                  <Text>Contractor marked work complete. Please approve or request rework.</Text>
                  <View style={{ flexDirection: 'row', gap: 8 }}>
                    <Button mode="contained" disabled={busyId === `sched-${s.id}`} onPress={() => void signoffSchedule(s.id, 'APPROVE')}>Approve Completion</Button>
                    <Button mode="outlined" disabled={busyId === `sched-${s.id}`} onPress={() => setReworkScheduleId(s.id)}>Request Rework</Button>
                  </View>
                  {reworkScheduleId === s.id && (
                    <View style={{ gap: 8, marginTop: 8 }}>
                      <TextInput label="Rework details" value={reworkNote} onChangeText={setReworkNote} multiline />
                      <Button mode="contained" disabled={busyId === `sched-${s.id}`} onPress={() => void signoffSchedule(s.id, 'REQUEST_REWORK')}>Submit Rework</Button>
                    </View>
                  )}
                </Card.Content>
              )}
            </Card>
          )) : <State title="No work schedules yet" description="Work schedules appear here once a quotation is scheduled." />}
        </View>
      )}

      {tab === 'INVOICES' && (
        <View style={{ gap: 12 }}>
          {invoices.length ? invoices.map((inv) => (
            <Card key={inv.id} mode="outlined">
              <Card.Title title={inv.invoice_number} subtitle={`${inv.status} · ${formatINR(inv.grand_total)}`} />
            </Card>
          )) : <State title="No invoices yet" description="Issued invoices and receipts appear here." />}
        </View>
      )}
    </Screen>
  );
}
