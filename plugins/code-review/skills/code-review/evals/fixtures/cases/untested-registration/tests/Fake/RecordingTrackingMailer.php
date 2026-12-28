<?php

declare(strict_types=1);

namespace App\Tests\Fake;

use App\Module\Shipping\Domain\Event\TrackingCode;
use App\Module\Shipping\Infrastructure\Mail\TrackingMailer;
use Override;

final class RecordingTrackingMailer implements TrackingMailer
{
    /** @var list<string> */
    public array $orderIds = [];

    #[Override]
    public function send(string $orderId, TrackingCode $trackingCode): void
    {
        $this->orderIds[] = $orderId;
    }
}
