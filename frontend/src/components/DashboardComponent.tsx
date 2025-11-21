import { useQuery } from "@tanstack/react-query";
import { getTemperatureDashboard } from "../api/dashboards";

const TemperatureDashboard: React.FC = () => {
  const { data, isLoading, error } = useQuery({
    queryKey: ["temperatureDashboard"],
    queryFn: getTemperatureDashboard,
  });

  if (isLoading) return <div>Loading...</div>;
  if (error) return <div>Error loading temperature dashboard.</div>;

  return (
    <div>
      <h2>Temperature Dashboard</h2>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </div>
  );
};

export default TemperatureDashboard;
