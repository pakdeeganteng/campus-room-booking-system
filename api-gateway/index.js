
require("dotenv").config();

const express = require("express");
const cors = require("cors");
const helmet = require("helmet");
const morgan = require("morgan");
const swaggerUi = require("swagger-ui-express");

const authRoutes = require("./routes/authRoutes");
const protectedRoutes = require("./routes/protectedRoutes");
const roomRoutes = require("./routes/roomRoutes");
const bookingRoutes = require("./routes/bookingRoutes");
const openapiSpec = require("./openapi");

const app = express();
const PORT = process.env.PORT || 8080;

app.use(helmet({
    contentSecurityPolicy: false
}));
app.use(cors());
app.use(express.json());
app.use(morgan("dev"));

app.get("/api/openapi.json", (req, res) => {
    res.status(200).json(openapiSpec);
});

app.use(
    "/api/docs",
    swaggerUi.serve,
    swaggerUi.setup(openapiSpec, {
        customSiteTitle: "Campus Room Booking System API"
    })
);

app.get("/health", (req, res) => {
    res.status(200).json({
        success: true,
        service: "API Gateway",
        status: "healthy"
    });
});

app.use("/api/auth", authRoutes);
app.use("/api", protectedRoutes);
app.use("/api/rooms", roomRoutes);
app.use("/api/bookings", bookingRoutes);

app.use((req, res) => {
    res.status(404).json({
        success: false,
        message: "Endpoint tidak ditemukan"
    });
});

app.use((err, req, res, next) => {
    console.error(err);

    res.status(err.statusCode || 500).json({
        success: false,
        message: err.statusCode ? err.message : "Internal Server Error"
    });
});

app.listen(PORT, () => {
    console.log(`API Gateway running on port ${PORT}`);
});
