<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\Auth\LoginController;
use App\Http\Controllers\DashboardController;
use App\Http\Controllers\StatisticsController;

Route::redirect('/', '/dashboard');
Route::get('/login', [LoginController::class, 'create'])->name('login');
Route::post('/login', [LoginController::class, 'store'])->middleware('throttle:5,1')->name('login.store');
Route::post('/logout', [LoginController::class, 'destroy'])->middleware('auth')->name('logout');
Route::get('/dashboard', [DashboardController::class, 'index'])->middleware('auth')->name('dashboard');
Route::get('/dashboard/data', [DashboardController::class, 'data'])->middleware('auth')->name('dashboard.data');
Route::get('/dashboard/statistics/data', [StatisticsController::class, 'data'])->middleware('auth')->name('dashboard.statistics.data');
Route::get('/dashboard/statistics/export', [StatisticsController::class, 'export'])->middleware('auth')->name('dashboard.statistics.export');
