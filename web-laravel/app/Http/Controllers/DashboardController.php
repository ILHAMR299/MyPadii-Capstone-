<?php

namespace App\Http\Controllers;

use App\Models\TelegramAnalysis;
use App\Services\StatisticsReportBuilder;
use Illuminate\Http\JsonResponse;
use Illuminate\View\View;

class DashboardController extends Controller
{
    public function index(StatisticsReportBuilder $statistics): View
    {
        [$analysisRecords, $stats, $diseaseCounts] = $this->dashboardSnapshot();

        return view('welcome', [
            'analysisRecords' => $analysisRecords,
            'stats' => $stats,
            'diseaseCounts' => $diseaseCounts,
            'statisticsFilters' => $statistics->defaultFilters(),
        ]);
    }

    public function data(): JsonResponse
    {
        [$records, $stats, $diseaseCounts] = $this->dashboardSnapshot();

        return response()
            ->json(['records' => $records, 'stats' => $stats, 'disease_counts' => $diseaseCounts])
            ->header('Cache-Control', 'no-store, private');
    }

    /** @return array{0: \Illuminate\Support\Collection, 1: array<string, int>, 2: array<string, int>} */
    private function dashboardSnapshot(): array
    {
        $records = TelegramAnalysis::query()->latest()->get();
        $today = now('Asia/Jakarta')->toDateString();

        $analysisRecords = $records->map(function (TelegramAnalysis $record): array {
            $createdAt = $record->created_at->timezone('Asia/Jakarta');
            $sender = $record->telegram_username
                ? '@'.$record->telegram_username
                : ($record->telegram_first_name ?: 'Pengguna Telegram');

            return [
                'id' => $record->id,
                'label' => $record->disease_label,
                'user' => $sender,
                'date' => $createdAt->format('d/m/Y'),
                'time' => $createdAt->format('H:i'),
                'report_text' => $record->report_text,
            ];
        })->values();

        $stats = [
            'total' => $records->count(),
            'today' => $records->filter(
                fn (TelegramAnalysis $record): bool => $record->created_at
                    ->timezone('Asia/Jakarta')
                    ->toDateString() === $today,
            )->count(),
            'telegram_users' => $records->pluck('telegram_user_id')->filter()->unique()->count(),
            'disease_types' => $records->pluck('disease_label')->unique()->count(),
        ];
        $diseaseCounts = $records
            ->groupBy('disease_label')
            ->map(fn ($group): int => $group->count())
            ->sortDesc()
            ->all();

        return [$analysisRecords, $stats, $diseaseCounts];
    }
}
