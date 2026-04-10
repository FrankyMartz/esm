import { useState, useEffect } from "react";
import Card from "@mui/material/Card";
import Box from "@mui/material/Box";
import Grid from "@mui/material/Grid";
import Typography from "@mui/material/Typography";
import Plot from "react-plotly.js";
import { stringify } from "query-string";

import {
  Title,
  useList,
  ListContextProvider,
  DataTable,
  fetchUtils,
} from "react-admin";

import { API_BASE_URL } from "../utils/common";

const httpClient = async (url: string, options = {}) => {
  const { status, headers, body, json } = await fetchUtils.fetchJson(
    url,
    options,
  );
  return { status, headers, body, json };
};

const TopDriversByWins = () => {
  const [data, setData] = useState();
  useEffect(() => {
    const query = {
      range: "[0, 9]",
    };
    const url = `${API_BASE_URL}/dashboard/top_drivers_by_wins?${stringify(query)}`;
    const options = {
      method: "GET",
      headers: new Headers({
        Accept: "application/json",
      }),
    };
    httpClient(url, options).then(({ json }) => {
      setData(json);
    });
  }, []);
  const listContext = useList({ data });
  if (data) {
    return (
      <ListContextProvider value={listContext}>
        <DataTable resource="drivers" sx={{ boxShadow: 1 }}>
          <DataTable.Col source="id" />
          <DataTable.Col source="full_name" />
          <DataTable.Col source="nationality" />
          <DataTable.Col source="number_of_wins" />
        </DataTable>
      </ListContextProvider>
    );
  }
  return null;
};

interface DriverTrajectoryRow {
  driver_name: string;
  year: number;
  points_per_race: number;
}

const DriverPerformanceTrajectory = () => {
  const [data, setData] = useState<DriverTrajectoryRow[]>([]);
  useEffect(() => {
    const query = { range: "[0, 999]" };
    const url = `${API_BASE_URL}/dashboard/driver_performance_trajectory?${stringify(query)}`;
    httpClient(url).then(({ json }) => setData(json as DriverTrajectoryRow[]));
  }, []);

  if (data.length === 0) return null;

  const drivers = [...new Set(data.map((d) => d.driver_name))];
  const traces = drivers.map((name) => {
    const rows = data.filter((d) => d.driver_name === name);
    return {
      x: rows.map((r) => r.year),
      y: rows.map((r) => r.points_per_race),
      type: "scatter" as const,
      mode: "lines+markers" as const,
      name,
    };
  });

  return (
    <Plot
      data={traces}
      layout={{
        xaxis: { title: { text: "Season" }, dtick: 1 },
        yaxis: { title: { text: "Points per Race" } },
        legend: { orientation: "h", y: -0.2 },
        margin: { t: 10 },
        autosize: true,
      }}
      useResizeHandler
      style={{ width: "100%", height: "400px" }}
    />
  );
};

interface ConstructorRow {
  constructor_name: string;
  year: number;
  season_points: number;
}

const ConstructorCompetitiveness = () => {
  const [data, setData] = useState<ConstructorRow[]>([]);
  useEffect(() => {
    const query = { range: "[0, 999]" };
    const url = `${API_BASE_URL}/dashboard/constructor_competitiveness?${stringify(query)}`;
    httpClient(url).then(({ json }) => setData(json as ConstructorRow[]));
  }, []);

  if (data.length === 0) return null;

  const constructors = [...new Set(data.map((d) => d.constructor_name))];
  const traces = constructors.map((name) => {
    const rows = data.filter((d) => d.constructor_name === name);
    return {
      x: rows.map((r) => r.year),
      y: rows.map((r) => r.season_points),
      type: "scatter" as const,
      mode: "lines+markers" as const,
      name,
    };
  });

  return (
    <Plot
      data={traces}
      layout={{
        xaxis: { title: { text: "Season" }, dtick: 1 },
        yaxis: { title: { text: "Season Points" } },
        legend: { orientation: "h", y: -0.2 },
        margin: { t: 10 },
        autosize: true,
      }}
      useResizeHandler
      style={{ width: "100%", height: "400px" }}
    />
  );
};

export const Dashboard = () => (
  <Card sx={{ m: 2, p: 2 }}>
    <Title title="F1 Dashboard" />
    <Box sx={{ flexGrow: 1 }}>
      <Grid container spacing={4}>
        <Grid size={6}>
          <Typography variant="h5" gutterBottom>
            Top Drivers by Wins
          </Typography>
          <TopDriversByWins />
        </Grid>
        <Grid size={6}>
          <Typography variant="h5" gutterBottom>
            Driver Performance Trajectory
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
            Tracks points-per-race efficiency across seasons for top active
            drivers — a key indicator of talent trajectory and contract timing
            for athlete representation.
          </Typography>
          <DriverPerformanceTrajectory />
        </Grid>
        <Grid size={12}>
          <Typography variant="h5" gutterBottom>
            Constructor Competitiveness
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
            Visualizes team performance trends over the past decade — essential
            for advising clients on team placement and identifying ascending
            organizations.
          </Typography>
          <ConstructorCompetitiveness />
        </Grid>
      </Grid>
    </Box>
  </Card>
);
