<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('rooms', function (Blueprint $table) {
            $table->string('name');
            $table->string('room_code')->unique();
            $table->string('location');
            $table->unsignedInteger('capacity');
            $table->text('facilities')->nullable();
            $table->text('description')->nullable();
            $table->boolean('status')->default(true);
        });
    }

    public function down(): void
    {
        Schema::table('rooms', function (Blueprint $table) {
            $table->dropUnique(['room_code']);
            $table->dropColumn([
                'name',
                'room_code',
                'location',
                'capacity',
                'facilities',
                'description',
                'status'
            ]);
        });
    }
};
