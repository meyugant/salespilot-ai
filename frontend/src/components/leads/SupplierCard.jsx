import { Star, MapPin, Clock } from "lucide-react";
import Card from "../ui/Card.jsx";

export default function SupplierCard({ supplier }) {
  return (
    <Card>
      <div className="flex items-start justify-between">
        <p className="font-medium text-slate-900">{supplier.name}</p>
        <div className="flex items-center gap-1 text-amber-500 text-sm font-medium">
          <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
          {supplier.rating.toFixed(1)}
        </div>
      </div>
      <div className="mt-2 space-y-1 text-sm text-slate-500">
        <p className="flex items-center gap-1.5">
          <MapPin className="w-3.5 h-3.5" /> {supplier.location}
        </p>
        <p className="flex items-center gap-1.5">
          <Clock className="w-3.5 h-3.5" /> {supplier.average_delivery_days} day delivery
        </p>
        <p>MOQ: {supplier.minimum_order_quantity} units</p>
      </div>
    </Card>
  );
}
