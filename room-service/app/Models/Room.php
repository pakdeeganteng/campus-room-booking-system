<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Room extends Model
{
    protected $fillable = [
        'name',
        'room_code',
        'location',
        'capacity',
        'facilities',
        'description',
        'status'
    ];

    protected $casts = [
        'capacity' => 'integer',
        'status' => 'boolean'
    ];
}
