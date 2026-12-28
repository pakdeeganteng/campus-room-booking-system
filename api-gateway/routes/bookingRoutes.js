const express = require("express");
const authMiddleware = require("../middleware/authMiddleware");

const router = express.Router();

const BOOKING_SERVICE_URL =
    process.env.BOOKING_SERVICE_URL || "http://127.0.0.1:8002";

async function proxyBookingService(req, res) {
    try {
        const userId = req.user?.sub;

        if (
            typeof userId !== "string" ||
            !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(userId)
        ) {
            return res.status(401).json({
                success: false,
                message: "Identitas pengguna tidak valid"
            });
        }

        const suffix = req.originalUrl.slice("/api/bookings".length);
        const targetUrl = `${BOOKING_SERVICE_URL}/api/bookings${suffix}`;

        const options = {
            method: req.method,
            headers: {
                Accept: "application/json",
                "X-User-Id": userId
            }
        };

        if (req.body && !["GET", "HEAD"].includes(req.method)) {
            options.headers["Content-Type"] = "application/json";
            options.body = JSON.stringify(req.body);
        }

        const response = await fetch(targetUrl, options);
        const responseBody = await response.text();

        res.status(response.status);

        const contentType = response.headers.get("content-type");

        if (contentType) {
            res.set("Content-Type", contentType);
        }

        return res.send(responseBody);
    } catch (error) {
        console.error("Booking Service connection error:", error.message);

        return res.status(502).json({
            success: false,
            message: "Booking Service tidak dapat dihubungi"
        });
    }
}

router.all("/", authMiddleware, proxyBookingService);
router.all("/:id", authMiddleware, proxyBookingService);

module.exports = router;
