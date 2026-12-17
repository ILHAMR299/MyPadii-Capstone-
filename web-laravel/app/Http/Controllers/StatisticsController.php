<?php

namespace App\Http\Controllers;

use App\Services\StatisticsExportService;
use App\Services\StatisticsReportBuilder;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Response;

class StatisticsController extends Controller
{
    public function data(Request $request, StatisticsReportBuilder $builder): JsonResponse
    {
        return response()
            ->json($builder->build($request->query()))
            ->header('Cache-Control', 'no-store, private');
    }

    public function export(
        Request $request,
        StatisticsReportBuilder $builder,
        StatisticsExportService $exporter,
    ): Response {
        $format = $request->query('format', 'pdf');
        abort_unless(in_array($format, ['pdf', 'xlsx'], true), 422, 'Format laporan tidak didukung.');

        $report = $builder->build($request->query(), true);
        $extension = $format === 'xlsx' ? 'xlsx' : 'pdf';
        $filename = sprintf(
            'mypadi-statistik-%s-%s-sampai-%s.%s',
            $report['filters']['period'],
            $report['filters']['from'],
            $report['filters']['to'],
            $extension,
        );
        $contents = $format === 'xlsx' ? $exporter->excel($report) : $exporter->pdf($report);
        $contentType = $format === 'xlsx'
            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            : 'application/pdf';

        return response($contents, 200, [
            'Content-Type' => $contentType,
            'Content-Disposition' => 'attachment; filename="'.$filename.'"',
            'Cache-Control' => 'no-store, private',
        ]);
    }
}
