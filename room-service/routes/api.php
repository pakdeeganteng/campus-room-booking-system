<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\Api\RoomController;

Route::apiResource('rooms', RoomController::class);
