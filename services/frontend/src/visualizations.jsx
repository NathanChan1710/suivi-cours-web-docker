import React, { useMemo } from 'react';
import { AgGridReact } from 'ag-grid-react';
import { AllCommunityModule, ModuleRegistry } from 'ag-grid-community';
import Highcharts from 'highcharts';
import HighchartsReact from 'highcharts-react-official';
import { chartData } from './study-data.js';

ModuleRegistry.registerModules([AllCommunityModule]);
const localeText = {
  page: 'Page', of: 'sur', to: 'à', nextPage: 'Suivante', previousPage: 'Précédente',
  firstPage: 'Première', lastPage: 'Dernière', pageSizeSelectorLabel: 'Lignes par page',
  filterOoo: 'Filtrer…', equals: 'Égal à', contains: 'Contient', notContains: 'Ne contient pas',
  startsWith: 'Commence par', endsWith: 'Se termine par', resetFilter: 'Réinitialiser',
  clearFilter: 'Effacer', applyFilter: 'Appliquer', selectAll: 'Tout sélectionner'
};

export function SessionsGrid({ sessions, onEdit, onDelete }) {
  const columns = useMemo(() => [
    { field: 'session_date', headerName: 'Date', width: 170, valueFormatter: p => new Date(p.value).toLocaleString('fr-FR') },
    { field: 'subject', headerName: 'Sujet', flex: 1, minWidth: 150 },
    { field: 'duration_minutes', headerName: 'Minutes', width: 105, maxWidth: 105 },
    { headerName: 'Actions', minWidth: 125, maxWidth: 140, sortable: false, filter: false,
      cellRenderer: p => <><button className="icon-button" aria-label="Modifier la séance" onClick={() => onEdit(p.data)}>✎</button><button className="icon-button" aria-label="Supprimer la séance" onClick={() => onDelete(p.data)}>×</button></> }
  ], [onEdit, onDelete]);
  const defaults = useMemo(() => ({ sortable: true, filter: true, resizable: true, minWidth: 95 }), []);
  return <div style={{ height: Math.min(420, Math.max(170, sessions.length * 42 + 65)), width: '100%', marginTop: 12 }}>
    <AgGridReact rowData={sessions} columnDefs={columns} defaultColDef={defaults} localeText={localeText} pagination paginationPageSize={10} paginationPageSizeSelector={false} suppressPaginationPanel={sessions.length <= 10} />
  </div>;
}

export function StudyChart({ courses }) {
  const data = chartData(courses);
  if (!data.length) return null;
  const options = {
    chart: { type: 'pie', backgroundColor: 'transparent' },
    title: { text: 'Répartition du temps par cours' },
    credits: { enabled: false },
    accessibility: { enabled: false },
    tooltip: { pointFormat: '<b>{point.y} min</b> ({point.percentage:.1f} %)' },
    series: [{ name: 'Minutes', data }]
  };
  return <section className="panel" style={{ marginBottom: 18 }}><HighchartsReact highcharts={Highcharts} options={options} /></section>;
}

export function CoursesGrid({ courses, onOpen, onEdit }) {
  const columns = useMemo(() => [
    { headerName: 'Détail', colId: 'open', width: 115, minWidth: 105, sortable: false, filter: false, resizable: false,
      cellRenderer: p => <button className="grid-open" aria-label={`Ouvrir le détail de ${p.data.title}`} onClick={() => onOpen(p.data)}>Ouvrir →</button> },
    { field: 'title', headerName: 'Cours', flex: 1.5, minWidth: 190,
      cellRenderer: p => <button className="course-title" onClick={() => onOpen(p.data)}>{p.value}</button> },
    { field: 'completed_lessons', headerName: 'Complétés', width: 115, minWidth: 105 },
    { field: 'total_lessons', headerName: 'Total prévu', width: 115, minWidth: 105 },
    { field: 'code', headerName: 'Code', width: 105, minWidth: 90 },
    { field: 'description', headerName: 'Description', flex: 2, minWidth: 170 },
    { headerName: 'Séances', width: 95, valueGetter: p => p.data.sessions.length, minWidth: 95 },
    { headerName: 'PDF', width: 80, valueGetter: p => p.data.documents.length, minWidth: 80 },
    { headerName: 'Modifier', sortable: false, filter: false, width: 95, minWidth: 90, maxWidth: 100,
      cellRenderer: p => <button className="icon-button" aria-label="Modifier le cours" onClick={() => onEdit(p.data)}>✎</button> }
  ], [onOpen, onEdit]);
  const defaults = useMemo(() => ({ sortable: true, filter: true, resizable: true, minWidth: 80 }), []);
  return <div style={{ height: Math.min(520, Math.max(200, courses.length * 42 + 85)), width:'100%' }}>
    <AgGridReact rowData={courses} columnDefs={columns} defaultColDef={defaults} localeText={localeText} pagination paginationPageSize={20} paginationPageSizeSelector={false} suppressPaginationPanel={courses.length <= 20} />
  </div>;
}
