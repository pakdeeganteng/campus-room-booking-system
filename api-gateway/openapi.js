module.exports = {
    openapi: "3.0.3",
    info: {
        title: "Campus Room Booking System API",
        version: "1.0.0",
        description:
            "API Gateway documentation for authentication, room, and booking services."
    },
    servers: [
        {
            url: "http://localhost:8080",
            description: "API Gateway local"
        }
    ],
    tags: [
        { name: "Authentication" },
        { name: "Rooms" },
        { name: "Bookings" }
    ],
    components: {
        securitySchemes: {
            bearerAuth: {
                type: "http",
                scheme: "bearer",
                bearerFormat: "JWT"
            }
        },
        schemas: {
            SuccessResponse: {
                type: "object",
                properties: {
                    success: { type: "boolean", example: true }
                }
            },
            ErrorResponse: {
                type: "object",
                properties: {
                    success: { type: "boolean", example: false },
                    message: { type: "string" }
                }
            },
            AuthUser: {
                type: "object",
                properties: {
                    id: { type: "string", format: "uuid" },
                    name: { type: "string" },
                    email: { type: "string", format: "email" },
                    role: { type: "string", enum: ["user", "admin"] }
                }
            },
            LoginResult: {
                type: "object",
                properties: {
                    user: { $ref: "#/components/schemas/AuthUser" },
                    token: { type: "string" }
                }
            },
            Room: {
                type: "object",
                properties: {
                    id: { type: "integer" },
                    name: { type: "string" },
                    room_code: { type: "string" },
                    location: { type: "string" },
                    capacity: { type: "integer", minimum: 1 },
                    facilities: { type: "string", nullable: true },
                    description: { type: "string", nullable: true },
                    status: { type: "boolean" }
                }
            },
            RoomInput: {
                type: "object",
                required: ["name", "room_code", "location", "capacity"],
                properties: {
                    name: { type: "string", maxLength: 255 },
                    room_code: { type: "string", maxLength: 255 },
                    location: { type: "string", maxLength: 255 },
                    capacity: { type: "integer", minimum: 1 },
                    facilities: { type: "string", nullable: true },
                    description: { type: "string", nullable: true },
                    status: { type: "boolean" }
                }
            },
            RoomUpdate: {
                type: "object",
                minProperties: 1,
                properties: {
                    name: { type: "string", maxLength: 255 },
                    room_code: { type: "string", maxLength: 255 },
                    location: { type: "string", maxLength: 255 },
                    capacity: { type: "integer", minimum: 1 },
                    facilities: { type: "string", nullable: true },
                    description: { type: "string", nullable: true },
                    status: { type: "boolean" }
                }
            },
            Booking: {
                type: "object",
                properties: {
                    id: { type: "string", format: "uuid" },
                    user_id: { type: "string", format: "uuid" },
                    room_id: { type: "integer" },
                    booking_date: { type: "string", format: "date" },
                    start_time: { type: "string", example: "09:00" },
                    end_time: { type: "string", example: "11:00" },
                    purpose: { type: "string" },
                    status: {
                        type: "string",
                        enum: ["pending", "confirmed", "cancelled", "rejected"]
                    }
                }
            },
            BookingInput: {
                type: "object",
                required: [
                    "room_id",
                    "booking_date",
                    "start_time",
                    "end_time",
                    "purpose"
                ],
                properties: {
                    room_id: { type: "integer", minimum: 1 },
                    booking_date: { type: "string", format: "date" },
                    start_time: { type: "string", pattern: "^\\d{2}:\\d{2}$" },
                    end_time: { type: "string", pattern: "^\\d{2}:\\d{2}$" },
                    purpose: { type: "string", maxLength: 255 }
                }
            },
            BookingUpdate: {
                type: "object",
                properties: {
                    room_id: { type: "integer", minimum: 1 },
                    booking_date: { type: "string", format: "date" },
                    start_time: { type: "string", pattern: "^\\d{2}:\\d{2}$" },
                    end_time: { type: "string", pattern: "^\\d{2}:\\d{2}$" },
                    purpose: { type: "string", maxLength: 255 }
                }
            }
        }
    },
    security: [],
    paths: {
        "/health": {
            get: {
                tags: ["Authentication"],
                summary: "API Gateway health",
                responses: {
                    "200": { description: "Gateway is healthy" }
                }
            }
        },
        "/api/auth/register": {
            post: {
                tags: ["Authentication"],
                summary: "Register a user",
                requestBody: {
                    required: true,
                    content: {
                        "application/json": {
                            schema: {
                                type: "object",
                                required: ["name", "email", "password"],
                                properties: {
                                    name: { type: "string", minLength: 2, maxLength: 100 },
                                    email: { type: "string", format: "email" },
                                    password: { type: "string", minLength: 8, maxLength: 72 }
                                }
                            }
                        }
                    }
                },
                responses: {
                    "201": { description: "User registered" },
                    "400": { description: "Invalid input" },
                    "409": { description: "Email already registered" }
                }
            }
        },
        "/api/auth/login": {
            post: {
                tags: ["Authentication"],
                summary: "Login and receive a JWT",
                requestBody: {
                    required: true,
                    content: {
                        "application/json": {
                            schema: {
                                type: "object",
                                required: ["email", "password"],
                                properties: {
                                    email: { type: "string", format: "email" },
                                    password: { type: "string" }
                                }
                            }
                        }
                    }
                },
                responses: {
                    "200": {
                        description: "Login result",
                        content: {
                            "application/json": {
                                schema: {
                                    type: "object",
                                    properties: {
                                        success: { type: "boolean" },
                                        message: { type: "string" },
                                        data: { $ref: "#/components/schemas/LoginResult" }
                                    }
                                }
                            }
                        }
                    },
                    "401": { description: "Invalid credentials" },
                    "403": { description: "Inactive account" }
                }
            }
        },
        "/api/profile": {
            get: {
                tags: ["Authentication"],
                summary: "Get the authenticated user",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Authenticated user profile" },
                    "401": { description: "Missing or invalid JWT" }
                }
            }
        },
        "/api/rooms": {
            get: {
                tags: ["Rooms"],
                summary: "List rooms",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Room list" },
                    "401": { description: "Missing or invalid JWT" }
                }
            },
            post: {
                tags: ["Rooms"],
                summary: "Create a room",
                security: [{ bearerAuth: [] }],
                requestBody: {
                    required: true,
                    content: {
                        "application/json": {
                            schema: { $ref: "#/components/schemas/RoomInput" }
                        }
                    }
                },
                responses: {
                    "201": { description: "Room created" },
                    "400": { description: "Invalid input" },
                    "401": { description: "Missing or invalid JWT" }
                }
            }
        },
        "/api/rooms/{id}": {
            parameters: [
                {
                    name: "id",
                    in: "path",
                    required: true,
                    schema: { type: "integer", minimum: 1 }
                }
            ],
            get: {
                tags: ["Rooms"],
                summary: "Get room detail",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Room detail" },
                    "404": { description: "Room not found" }
                }
            },
            put: {
                tags: ["Rooms"],
                summary: "Update a room",
                security: [{ bearerAuth: [] }],
                requestBody: {
                    content: {
                        "application/json": {
                            schema: { $ref: "#/components/schemas/RoomInput" }
                        }
                    }
                },
                responses: {
                    "200": { description: "Room updated" },
                    "400": { description: "Invalid input" },
                    "404": { description: "Room not found" }
                }
            },
            patch: {
                tags: ["Rooms"],
                summary: "Partially update a room",
                description: "Partially update a room",
                security: [{ bearerAuth: [] }],
                requestBody: {
                    required: true,
                    content: {
                        "application/json": {
                            schema: { $ref: "#/components/schemas/RoomUpdate" }
                        }
                    }
                },
                responses: {
                    "200": { description: "Room updated" },
                    "400": { description: "Invalid input" },
                    "404": { description: "Room not found" }
                }
            },
            delete: {
                tags: ["Rooms"],
                summary: "Delete a room",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Room deleted" },
                    "404": { description: "Room not found" }
                }
            }
        },
        "/api/bookings": {
            get: {
                tags: ["Bookings"],
                summary: "List bookings owned by the authenticated user",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Booking list" },
                    "401": { description: "Missing or invalid JWT" }
                }
            },
            post: {
                tags: ["Bookings"],
                summary: "Create a booking",
                security: [{ bearerAuth: [] }],
                requestBody: {
                    required: true,
                    content: {
                        "application/json": {
                            schema: { $ref: "#/components/schemas/BookingInput" }
                        }
                    }
                },
                responses: {
                    "201": { description: "Booking created" },
                    "400": { description: "Invalid input" },
                    "409": { description: "Schedule conflict" },
                    "401": { description: "Missing or invalid JWT" }
                }
            }
        },
        "/api/bookings/availability": {
            get: {
                tags: ["Bookings"],
                summary: "Check booking availability",
                description:
                    "Availability is informational. It does not reserve or lock the schedule.",
                security: [{ bearerAuth: [] }],
                parameters: [
                    { name: "room_id", in: "query", required: true, schema: { type: "integer", minimum: 1 } },
                    { name: "booking_date", in: "query", required: true, schema: { type: "string", format: "date" } },
                    { name: "start_time", in: "query", required: true, schema: { type: "string", pattern: "^\\d{2}:\\d{2}$" } },
                    { name: "end_time", in: "query", required: true, schema: { type: "string", pattern: "^\\d{2}:\\d{2}$" } },
                    { name: "exclude_booking_id", in: "query", required: false, schema: { type: "string", format: "uuid" } }
                ],
                responses: {
                    "200": {
                        description: "Availability result",
                        content: {
                            "application/json": {
                                schema: {
                                    type: "object",
                                    properties: {
                                        success: { type: "boolean" },
                                        available: { type: "boolean" }
                                    }
                                }
                            }
                        }
                    },
                    "400": { description: "Invalid input" },
                    "404": { description: "Excluded booking not found or not owned" },
                    "401": { description: "Missing or invalid JWT" }
                }
            }
        },
        "/api/bookings/{id}": {
            parameters: [
                {
                    name: "id",
                    in: "path",
                    required: true,
                    schema: { type: "string", format: "uuid" }
                }
            ],
            get: {
                tags: ["Bookings"],
                summary: "Get booking detail",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Booking detail" },
                    "404": { description: "Booking not found" }
                }
            },
            patch: {
                tags: ["Bookings"],
                summary: "Update a pending booking",
                security: [{ bearerAuth: [] }],
                requestBody: {
                    required: true,
                    content: {
                        "application/json": {
                            schema: { $ref: "#/components/schemas/BookingUpdate" }
                        }
                    }
                },
                responses: {
                    "200": { description: "Booking updated" },
                    "400": { description: "Invalid input" },
                    "404": { description: "Booking not found" },
                    "409": { description: "Status changed or schedule conflict" }
                }
            },
            delete: {
                tags: ["Bookings"],
                summary: "Cancel a pending or confirmed booking",
                security: [{ bearerAuth: [] }],
                responses: {
                    "200": { description: "Booking cancelled" },
                    "404": { description: "Booking not found" },
                    "409": { description: "Status already changed or not cancellable" }
                }
            }
        }
    }
};
