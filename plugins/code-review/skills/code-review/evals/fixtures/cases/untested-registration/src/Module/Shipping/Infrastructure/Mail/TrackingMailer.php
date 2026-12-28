<?php

declare(strict_types=1);

namespace App\Module\Shipping\Infrastructure\Mail;

use App\Module\Shipping\Domain\Event\TrackingCode;

interface TrackingMailer
{
    public function send(string $orderId, TrackingCode $trackingCode): void;
}
