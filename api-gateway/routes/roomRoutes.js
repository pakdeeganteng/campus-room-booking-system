const express = require("express");
const authMiddleware = require("../middleware/authMiddleware");

const router = express.Router();

const ROOM_SERVICE_URL =
    process.env.ROOM_SERVICE_URL || "http://127.0.0.1:8001";

async function proxyRoomService(req, res) {
    try {
        const suffix = req.originalUrl.slice("/api/rooms".length);
        const targetUrl = `${ROOM_SERVICE_URL}/api/rooms${suffix}`;

        const options = {
            method: req.method,
            headers: {
                Accept: "application/json"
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
        console.error("Room Service connection error:", error.message);

        return res.status(502).json({
            success: false,
            message: "Room Service tidak dapat dihubungi"
        });
    }
}

router.all("/", authMiddleware, proxyRoomService);
router.all("/:id", authMiddleware, proxyRoomService);

module.exports = router;
